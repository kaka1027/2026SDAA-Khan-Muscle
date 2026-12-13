import re
import secrets

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from core import COOKIE, ROLE_NAMES, RuleError, audit, db, now, recently_verified, require, token_hash, write


bp = Blueprint('auth', __name__)
DEMO_PASSWORD = 'TrailDemo!2026'
DEMO_USERS = (
    ('林晓', 'member@outdoor.test', 'USER'),
    ('陈远', 'leader@outdoor.test', 'LEADER'),
    ('周宁', 'admin@outdoor.test', 'ADMIN'),
)


def password_hash(password):
    return generate_password_hash(password, method='scrypt')


DUMMY_HASH = password_hash(secrets.token_urlsafe(24))


def login_page():
    if request.method == 'GET':
        return redirect(url_for('home')) if g.user else render_template('login.html', accounts=DEMO_USERS)

    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    target = token_hash(email)
    ip = token_hash(request.remote_addr or 'local')
    timestamp = now()
    with write() as con:
        con.execute('DELETE FROM auth_attempts WHERE occurred_at<=?', (timestamp - 900,))
        target_failures = con.execute('SELECT COUNT(*) FROM auth_attempts WHERE target=?', (target,)).fetchone()[0]
        ip_failures = con.execute('SELECT COUNT(*) FROM auth_attempts WHERE ip=?', (ip,)).fetchone()[0]
        if target_failures >= 5 or ip_failures >= 50:
            raise RuleError('密码尝试次数过多，请稍后重试。', 429)

        user = con.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        stored_hash = user['password_hash'] if user else DUMMY_HASH
        matched = len(password) <= 128 and check_password_hash(stored_hash, password)
        if not (user and matched):
            con.execute('INSERT INTO auth_attempts VALUES (?,?,?)', (target, ip, timestamp))
            return render_template('login.html', accounts=DEMO_USERS, failed=True), 401

        con.execute('DELETE FROM auth_attempts WHERE target=?', (target,))
        if g.login_session:
            con.execute('UPDATE sessions SET revoked_at=? WHERE token_hash=?',
                        (timestamp, g.login_session['token_hash']))
        token = secrets.token_urlsafe(32)
        con.execute('''INSERT INTO sessions(token_hash,user_id,created_at,last_seen_at,expires_at)
                       VALUES (?,?,?,?,?)''', (token_hash(token), user['id'], timestamp, timestamp, timestamp + 43200))

    response = redirect(url_for('home'))
    response.set_cookie(COOKIE, token, max_age=43200, httponly=True, samesite='Lax', secure=request.is_secure)
    return response


@bp.post('/logout')
@require()
def logout():
    with write() as con:
        con.execute('UPDATE sessions SET revoked_at=? WHERE token_hash=?', (now(), g.login_session['token_hash']))
    response = redirect(url_for('login'))
    response.delete_cookie(COOKIE, httponly=True, samesite='Lax', secure=request.is_secure)
    return response


@bp.get('/account')
@require()
def account():
    return render_template('account.html', roles=ROLE_NAMES)


@bp.post('/account/reauth')
@require('ADMIN')
def reauth():
    password = request.form.get('password', '')
    if len(password) > 128 or not check_password_hash(g.user['password_hash'], password):
        raise RuleError('管理员密码错误。', 403)
    with write() as con:
        con.execute('UPDATE sessions SET reauth_at=? WHERE token_hash=?', (now(), g.login_session['token_hash']))
    flash('身份已验证，5 分钟内可执行需复核的操作。')
    return redirect(url_for('auth.account'))


@bp.route('/admin/users', methods=['GET', 'POST'])
@require('ADMIN')
def users():
    if request.method == 'POST':
        recently_verified()
        email = request.form.get('email', '').strip().lower()
        name = request.form.get('name', '').strip()
        role = request.form.get('role')
        password = request.form.get('password', '')
        if (not re.fullmatch(r'[a-z0-9][a-z0-9._+-]{0,62}@outdoor\.test', email)
                or not 1 <= len(name) <= 60 or role not in ROLE_NAMES or not 12 <= len(password) <= 128):
            raise RuleError('请输入有效姓名、@outdoor.test 演示邮箱、角色以及 12 至 128 字符的密码。')
        hashed = password_hash(password)
        with write() as con:
            if con.execute('SELECT 1 FROM users WHERE email=?', (email,)).fetchone():
                raise RuleError('该演示邮箱已存在。', 409)
            result = con.execute('''INSERT INTO users(display_name,email,password_hash,role,registered_at)
                                    VALUES (?,?,?,?,?)''', (name, email, hashed, role, now()))
            audit(con, 'USER', result.lastrowid, 'DEMO_ACCOUNT_CREATED', ROLE_NAMES[role])
        flash('演示账号已创建。')
        return redirect(url_for('auth.users'))
    rows = db().execute('SELECT id,display_name,email,role,status FROM users ORDER BY id').fetchall()
    return render_template('users.html', users=rows, roles=ROLE_NAMES)


def seed_accounts(con, timestamp):
    for display_name, email, role in DEMO_USERS:
        if not con.execute('SELECT 1 FROM users WHERE email=?', (email,)).fetchone():
            con.execute('''INSERT INTO users(display_name,email,password_hash,role,registered_at)
                           VALUES (?,?,?,?,?)''', (display_name, email, password_hash(DEMO_PASSWORD), role, timestamp))
    return con.execute("SELECT id FROM users WHERE email='leader@outdoor.test'").fetchone()['id']
