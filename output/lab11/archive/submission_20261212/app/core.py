import hashlib
import json
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import abort, current_app, g, redirect, url_for


SHANGHAI = timezone(timedelta(hours=8), 'Asia/Shanghai')
ROLE_NAMES = {'USER': '普通用户', 'LEADER': '领队', 'ADMIN': '管理员'}
COOKIE = 'outdoor_session'


class RuleError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def now():
    return int(time.time())


def local_time(value, pattern='%m-%d %H:%M'):
    return datetime.fromtimestamp(value, SHANGHAI).strftime(pattern) if value is not None else '—'


def parse_time(value):
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=SHANGHAI)
        return int(parsed.timestamp())
    except (TypeError, ValueError, OverflowError, OSError) as error:
        raise RuleError('请输入有效日期和时间。') from error


def connect(path):
    connection = sqlite3.connect(path, timeout=8, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    return connection


def db():
    if 'db' not in g:
        g.db = connect(current_app.config['DATABASE'])
    return g.db


@contextmanager
def write():
    con = db()
    con.execute('BEGIN IMMEDIATE')
    try:
        yield con
        con.commit()
    except BaseException:
        con.rollback()
        raise


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def require(*roles):
    def decorate(view):
        @wraps(view)
        def authorize(*args, **kwargs):
            if g.user is None:
                return redirect(url_for('login'))
            if roles and (g.user['role'] not in roles or g.user['status'] != 'ACTIVE'):
                abort(403)
            return view(*args, **kwargs)
        return authorize
    return decorate


def eligible(con, user_id):
    user = con.execute('SELECT status FROM users WHERE id = ?', (user_id,)).fetchone()
    if user is None or user['status'] != 'ACTIVE':
        raise RuleError('账号当前无法报名或预约。', 403)
    from governance_model import blocked
    if blocked(con, user_id, now()):
        raise RuleError('当前存在有效限制，暂不能报名或预约。', 403)


def audit(con, group, object_id, action, detail=''):
    actor = getattr(g, 'user', None)
    if not isinstance(detail, str):
        detail = json.dumps(detail, ensure_ascii=False)
    con.execute('''INSERT INTO audit_logs(actor_id,actor_role,object_type,object_id,action,detail,request_id,occurred_at)
                   VALUES (?,?,?,?,?,?,?,?)''',
                (actor['id'] if actor else None, actor['role'] if actor else 'SYSTEM', group,
                 object_id, action, detail, getattr(g, 'request_id', secrets.token_hex(8)), now()))


def notify(con, user_id, title, body, important=False):
    con.execute('INSERT INTO notifications(user_id,title,body,important,created_at) VALUES (?,?,?,?,?)',
                (user_id, title, body, int(important), now()))


def recently_verified():
    verified = g.login_session['reauth_at']
    if verified is None or now() - verified >= 300:
        raise RuleError('请先在账号页面重新验证管理员密码，再回来提交。', 403)
