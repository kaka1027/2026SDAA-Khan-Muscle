import hmac
import os
import re
import secrets
import sqlite3
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for
from markupsafe import Markup

import activity
import auth
import equipment
import governance
from core import COOKIE, ROLE_NAMES, RuleError, connect, db, local_time, now, require, token_hash, write


ROOT = Path(__file__).resolve().parent


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = connect(path)
    try:
        con.execute('PRAGMA journal_mode = WAL')
        for name in ('core', 'activity', 'equipment', 'governance'):
            con.executescript((ROOT / f'{name}.sql').read_text(encoding='utf-8-sig'))
        con.execute('CREATE TABLE IF NOT EXISTS demo_seed (version INTEGER PRIMARY KEY)')
        con.execute('BEGIN IMMEDIATE')
        if con.execute('INSERT OR IGNORE INTO demo_seed VALUES (1)').rowcount:
            from activity_model import seed as seed_activities
            from equipment_model import seed as seed_equipment
            timestamp = now()
            leader = auth.seed_accounts(con, timestamp)
            seed_activities(con, leader, timestamp)
            seed_equipment(con, leader, timestamp)
        con.commit()
    finally:
        con.close()


def csrf_field():
    return Markup('<input type="hidden" name="csrf_token" value="{}">').format(g.csrf)


def create_app(database=None):
    app = Flask(__name__)
    path = Path(database or os.getenv('OUTDOOR_DB', ROOT / 'data' / 'outdoor.sqlite3')).resolve()
    app.config.update(DATABASE=path, SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=18 * 1024 * 1024,
                      MAX_FORM_MEMORY_SIZE=512 * 1024)
    initialize(path)
    app.add_url_rule('/login', endpoint='login', view_func=auth.login_page, methods=['GET', 'POST'])
    for blueprint in (auth.bp, activity.bp, equipment.bp, governance.bp):
        app.register_blueprint(blueprint)
    app.jinja_env.globals.update(csrf=csrf_field, role_names=ROLE_NAMES)
    app.jinja_env.filters.update(dt=local_time, full_dt=lambda value: local_time(value, '%Y-%m-%d %H:%M'))

    @app.teardown_appcontext
    def close_connection(_error):
        connection = g.pop('db', None)
        if connection is not None:
            connection.close()

    @app.before_request
    def request_context():
        g.user = None
        g.login_session = None
        g.request_id = secrets.token_hex(8)
        if request.endpoint == 'static':
            return
        cookie = request.cookies.get('outdoor_csrf', '')
        g.new_csrf = re.fullmatch(r'[a-zA-Z0-9_-]{43}', cookie) is None
        g.csrf = secrets.token_urlsafe(32) if g.new_csrf else cookie
        if request.method == 'POST':
            submitted = request.form.get('csrf_token', '')
            if g.new_csrf or not hmac.compare_digest(g.csrf.encode(), submitted.encode()):
                raise RuleError('表单校验失败。请刷新页面后重试。', 403)

        token = request.cookies.get(COOKIE, '')
        if re.fullmatch(r'[a-zA-Z0-9_-]{43}', token):
            timestamp = now()
            g.login_session = db().execute('''SELECT * FROM sessions WHERE token_hash=?
                AND revoked_at IS NULL AND expires_at>? AND last_seen_at>?''',
                (token_hash(token), timestamp, timestamp - 1800)).fetchone()
            if g.login_session:
                g.user = db().execute('SELECT * FROM users WHERE id=?', (g.login_session['user_id'],)).fetchone()
                if timestamp - g.login_session['last_seen_at'] >= 1:
                    db().execute('UPDATE sessions SET last_seen_at=MAX(last_seen_at,?) WHERE token_hash=?',
                                 (timestamp, g.login_session['token_hash']))

    @app.after_request
    def response_headers(response):
        if getattr(g, 'new_csrf', False):
            response.set_cookie('outdoor_csrf', g.csrf, httponly=True, samesite='Strict', secure=request.is_secure)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['X-Frame-Options'] = 'DENY'
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.errorhandler(RuleError)
    def business_error(error):
        return render_template('error.html', message=str(error), status=error.status), error.status

    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def request_error(error):
        messages = {403: '当前角色或账号无权执行此操作。', 404: '无法找到该页面或记录。', 413: '提交内容超过大小限制。'}
        return render_template('error.html', status=error.code, message=messages[error.code]), error.code

    @app.errorhandler(sqlite3.IntegrityError)
    def conflict(error):
        app.logger.warning('Data constraint rejected a request. request_id=%s', g.request_id)
        return render_template('error.html', status=409, message='记录已变化或违反数据约束，请核对后重试。'), 409

    @app.errorhandler(500)
    def unexpected(_error):
        return render_template('error.html', status=500, message='处理失败，请核对原操作结果后再试。'), 500

    @app.get('/')
    @require()
    def home():
        con = db()
        actor = g.user['id']
        timestamp = now()
        activities = con.execute('''SELECT a.*, u.display_name AS leader_name,
            (SELECT COUNT(*) FROM registrations r WHERE r.activity_id=a.id
             AND r.status IN ('REGISTERED','CHECKED_IN','COMPLETED')) AS participant_count
            FROM activities a JOIN users u ON u.id=a.leader_id
            WHERE a.status='PUBLISHED' AND a.starts_at>? ORDER BY a.starts_at LIMIT 3''', (timestamp,)).fetchall()
        unread = con.execute('''SELECT COUNT(*) FROM notifications WHERE user_id=? AND read_at IS NULL''', (actor,)).fetchone()[0]
        important = con.execute('''SELECT * FROM notifications WHERE user_id=? AND important=1 AND read_at IS NULL
                                    ORDER BY id DESC LIMIT 3''', (actor,)).fetchall()
        return render_template('home.html', activities=activities, unread=unread, important=important)

    @app.get('/inbox')
    @require()
    def inbox():
        rows = db().execute('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 200',
                            (g.user['id'],)).fetchall()
        return render_template('inbox.html', messages=rows)

    @app.post('/inbox/read')
    @require()
    def read_message():
        message_id = request.form.get('message_id', type=int)
        if not message_id:
            abort(404)
        with write() as con:
            result = con.execute('UPDATE notifications SET read_at=COALESCE(read_at,?) WHERE id=? AND user_id=?',
                                 (now(), message_id, g.user['id']))
            if not result.rowcount:
                abort(404)
        return redirect(url_for('inbox'))

    @app.get('/admin/audit')
    @require('ADMIN')
    def audit_log():
        actor = request.args.get('actor', type=int)
        object_id = request.args.get('object_id', type=int)
        category = request.args.get('category', '').strip()[:60]
        filters, params = [], []
        for value, field in ((actor, 'a.actor_id'), (object_id, 'a.object_id'), (category, 'a.object_type')):
            if value:
                filters.append(f'{field}=?')
                params.append(value)
        condition = ' WHERE ' + ' AND '.join(filters) if filters else ''
        rows = db().execute('''SELECT a.*,u.display_name FROM audit_logs a LEFT JOIN users u ON u.id=a.actor_id'''
                            + condition + ' ORDER BY a.id DESC LIMIT 200', params).fetchall()
        return render_template('audit.html', entries=rows, actor=actor, object_id=object_id, category=category)

    return app
