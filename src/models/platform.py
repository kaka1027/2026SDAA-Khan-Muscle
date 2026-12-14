"""Domain model: permissions, state machines and atomic scheduling rules.

This module knows nothing about HTTP or HTML. All time values are normalized UTC.
"""
import base64
import binascii
import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
import zlib
from datetime import datetime, timedelta, timezone
from models.coach import SPORT_TYPES
from models.messages import payload

ACTIVE_REGISTRATIONS = "('registered','checked_in','completed')"
CAN_UNPUBLISH = """a.owner_id=? AND a.status='published' AND a.start>?
                   AND NOT EXISTS (SELECT 1 FROM registrations WHERE activity_id=a.id)"""
ACTIVITY_FIELDS = ('title','description','route','place','start','end','deadline','difficulty','capacity','safety')
IMPORTANT_NOTIFICATIONS = ('loan.overdue','violation.created','violation.reviewed','appeal.reviewed',
                           'activity.approved','activity.rejected','activity.cancelled','equipment.changed',
                           'cancellation.reviewed','capacity.reviewed','violation.revoked','credit.restricted')
BEIJING = timezone(timedelta(hours=8))
EQUIPMENT_FIELDS = ('asset','name','type','description','place','available_from','available_to','opens','closes')


def pickup_deadline(booking):
    return min(parse(booking['end']), parse(booking['start']) + timedelta(hours=2))


LOAN_PRIORITY = ('overdue', 'pending_inspection', 'borrowed', 'reserved')


def loan_status(booking):
    return 'pending_inspection' if booking['status']=='borrowed' and booking['received'] else booking['status']


def loan_summary(counts):
    total = sum(counts.values())
    status = next((name for name in LOAN_PRIORITY if counts.get(name)), None)
    cancelled = counts.get('cancelled', 0)
    if not status:
        status = 'cancelled' if cancelled == total else 'completed' if counts.get('completed') == total else 'ended'
    open_loans = sum(counts.get(name, 0) for name in LOAN_PRIORITY[:-1])
    return {'status':status,'counts':counts,'total':total,
            'partial_cancelled':0 < cancelled < total,'partial_borrowed':0 < open_loans < total}


def equipment_terms(equipment):
    fields = (*EQUIPMENT_FIELDS,'revision_id')
    return {key: equipment[key] for key in fields}


def service_at(terms, when):
    if not parse(terms['available_from']) <= when <= parse(terms['available_to']):
        return False
    opens, closes = terms.get('opens'), terms.get('closes')
    if not opens or not closes:
        return True
    local_time = when.astimezone(BEIJING).strftime('%H:%M')
    return opens <= local_time < closes if opens < closes else local_time >= opens or local_time < closes


def now():
    return datetime.now(timezone.utc)


def stamp(value=None):
    return (value or now()).astimezone(timezone.utc).isoformat(timespec='seconds')


def parse(value):
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is None:
            raise ValueError()
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise DomainError('INVALID', '时间必须包含时区')


class DomainError(Exception):
    def __init__(self, code, message, status=400):
        self.code, self.message, self.status = code, message, status
        super().__init__(message)


def require(condition, message, code='INVALID', status=400):
    if not condition:
        raise DomainError(code, message, status)


def password_hash(password):
    require(isinstance(password, str) and 10 <= len(password) <= 128, '密码须为 10–128 位')
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return salt + ':' + digest


def password_ok(password, encoded):
    if not isinstance(password, str) or len(password) > 128:
        return False
    salt, expected = encoded.split(':')
    actual = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return hmac.compare_digest(actual, expected)


def row(db, table, key):
    result = db.execute(f'SELECT * FROM {table} WHERE id=?', (key,)).fetchone()
    require(result is not None, '记录不存在', 'NOT_FOUND', 404)
    return dict(result)


class Platform:
    def __init__(self, database, send_code=None):
        self.database = database
        self.send_code = send_code
        self.code_key = secrets.token_bytes(32)
        # Bound Python/SQLite row conversion contention under many reader threads.
        self.snapshot_lock=threading.Lock()
        self.scheduler_lock=threading.Lock()

    def audit(self, db, user, action, kind, key, summary, request, result='success'):
        db.execute('INSERT INTO audit(actor_id,role,created,action,object_type,object_id,request_id,summary,result) VALUES(?,?,?,?,?,?,?,?,?)',
                   (user['id'], user['role'], stamp(), action, kind, key, request, summary, result))

    def audit_change(self, db, user, action, kind, key, before, after, request, **details):
        summary = json.dumps({'before':before,'after':after,**details},ensure_ascii=False)
        self.audit(db,user,action,kind,key,summary,request)

    def notify(self, db, user_id, message):
        # Queue transactionally; delivery failures must never undo business state.
        key,params=payload(message)
        db.execute('INSERT INTO notification_outbox(user_id,message,created,message_key,message_params) VALUES(?,?,?,?,?)', (user_id, message, stamp(),key,json.dumps(params,ensure_ascii=False)))

    def deliver_notifications(self):
        with self.database.transaction() as db:
            pending = db.execute('SELECT * FROM notification_outbox WHERE delivered=0 AND attempts<4 AND (retry_at IS NULL OR retry_at<=?)',(stamp(),)).fetchall()
            for notification in pending:
                self.deliver_next(db,notification)

    def deliver_next(self, db, notification):
        key = notification['id']
        db.execute('SAVEPOINT delivery')
        try:
            self.deliver_notification(db,notification)
        except Exception as error:
            db.execute('ROLLBACK TO delivery')
            db.execute('UPDATE notification_outbox SET attempts=attempts+1,retry_at=?,failure=? WHERE id=?',
                       (stamp(now()+timedelta(minutes=1)),type(error).__name__,key))
            logging.error('Notification storage failed for outbox %s: %s',key,type(error).__name__)
        else:
            db.execute('UPDATE notification_outbox SET delivered=1,attempts=attempts+1,retry_at=NULL,failure=NULL WHERE id=?',(key,))
        db.execute('RELEASE delivery')

    def deliver_notification(self, db, notification):
        key,params=payload(notification['message'])
        db.execute('INSERT OR IGNORE INTO notifications(user_id,message,created,outbox_id,message_key,message_params) VALUES(?,?,?,?,?,?)',
                   (notification['user_id'],notification['message'],notification['created'],notification['id'],notification['message_key'] or key,notification['message_params'] or json.dumps(params,ensure_ascii=False)))

    def eligible(self, db, user):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        blocked = db.execute('SELECT 1 FROM restrictions WHERE user_id=? AND revoked=0 AND start<=? AND end>?', (user['id'], stamp(), stamp())).fetchone()
        require(not blocked, '信用受限期间不能新增报名和预约', 'RESTRICTED', 403)

    def owner(self, user, item):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        require(user['role'] == 'leader' and item['owner_id'] == user['id'], '仅负责此记录的领队可操作', 'FORBIDDEN', 403)

    def admin(self, user, data=None):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        require(user['role'] == 'admin', '需要管理员权限', 'FORBIDDEN', 403)
        if data is not None:
            require(password_ok(data.get('password', ''), user['password']), '请重新验证管理员密码', 'FORBIDDEN', 403)

    def authenticate(self, token):
        t = stamp()
        with self.database.read() as db:
            result = db.execute('SELECT u.*,s.last_seen FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>? AND s.last_seen>?', (token,t,stamp(now()-timedelta(minutes=30)))).fetchone()
        require(result, '请先登录', 'UNAUTHENTICATED', 401)
        if result['last_seen'] != t:
            with self.database.transaction() as db:
                updated = db.execute('UPDATE sessions SET last_seen=MAX(last_seen,?) WHERE token=?', (t,token))
                require(updated.rowcount, '请先登录', 'UNAUTHENTICATED', 401)
        user = dict(result)
        del user['last_seen']
        return user

    def code_digest(self, challenge, code):
        return hmac.digest(self.code_key, f'{challenge}:{code}'.encode(), 'sha256').hex()

    def issue_code(self, data, ip, demo, purpose, user=None):
        account = str(data.get('account','')).strip().lower()
        require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+|1[3-9]\d{9}',account), '请输入邮箱或中国大陆手机号')
        require(purpose in ('signup','reset','contact'), '验证码用途无效')
        simulated = demo and account.endswith('@example.test')
        require(simulated or self.send_code, '当前验证渠道不可用，请稍后重试', 'UNAVAILABLE', 503)
        if purpose == 'contact':
            require(user and user['active'] and password_ok(data.get('password'),user['password']), '请重新验证账号密码','FORBIDDEN',403)
        generated = f'{secrets.randbelow(1_000_000):06d}'
        challenge = secrets.token_urlsafe(24)
        with self.database.transaction() as db:
            if purpose == 'reset':
                known = db.execute('SELECT 1 FROM verified_contacts WHERE account=? UNION SELECT 1 FROM users WHERE ? AND account=?',(account,simulated,account)).fetchone()
                require(known, '当前验证渠道不可用，请稍后重试', 'UNAVAILABLE', 503)
            recent = stamp(now()-timedelta(hours=1))
            per_contact = db.execute('SELECT COUNT(*),MAX(created) FROM verification_codes WHERE account=? AND created>?',(account,recent)).fetchone()
            per_ip = db.execute('SELECT COUNT(*) FROM verification_codes WHERE ip=? AND created>?',(ip,recent)).fetchone()[0]
            require(per_contact[0] < 5 and per_ip < 30 and (not per_contact[1] or now()-parse(per_contact[1]) >= timedelta(seconds=60)), '验证码发送过于频繁，请稍后重试','RATE_LIMITED',429)
            subject = f'contact:{user["id"]}' if purpose == 'contact' else purpose
            db.execute('UPDATE verification_codes SET used=1 WHERE account=? AND purpose=?',(account,subject))
            db.execute('INSERT INTO verification_codes(id,account,purpose,ip,digest,created) VALUES(?,?,?,?,?,?)',
                       (challenge,account,subject,ip,self.code_digest(challenge,generated),stamp()))
        if not simulated:
            try:
                self.send_code(account, generated)
            except Exception:
                with self.database.transaction() as db:
                    db.execute('UPDATE verification_codes SET used=1 WHERE id=?',(challenge,))
                raise DomainError('UNAVAILABLE','验证渠道发送失败，请稍后重试',503) from None
        return {'challenge':challenge, 'demo_code':generated} if simulated else {'challenge':challenge}

    def verify_code(self, data, account, purpose, apply):
        # Wrong attempts must persist even when the business operation is rejected.
        with self.database.transaction() as db:
            code = db.execute('SELECT * FROM verification_codes WHERE id=? AND account=? AND purpose=?',
                              (data.get('challenge'),account,purpose)).fetchone()
            require(code and not code['used'] and code['failures']<5 and now()<parse(code['created'])+timedelta(minutes=5), '验证码无效或已过期')
            if hmac.compare_digest(code['digest'], self.code_digest(code['id'], data.get('code',''))):
                result = apply(db)
                db.execute('UPDATE verification_codes SET used=1 WHERE id=?',(code['id'],))
                return result
            db.execute('UPDATE verification_codes SET failures=failures+1 WHERE id=?',(code['id'],))
        raise DomainError('INVALID','验证码无效或已过期')

    def signup(self, data):
        account = str(data.get('account', '')).strip().lower()
        require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+|1[3-9]\d{9}', account), '请输入邮箱或中国大陆手机号')
        name = str(data.get('name', '')).strip()
        require(1 <= len(name) <= 40, '请输入姓名（最多40字）')
        hashed = password_hash(data.get('password'))
        def create(db):
            require(not db.execute('SELECT 1 FROM users WHERE account=? UNION SELECT 1 FROM verified_contacts WHERE account=?', (account,account)).fetchone(), '账号已存在', 'CONFLICT', 409)
            key = db.execute('INSERT INTO users(account,name,password,created) VALUES(?,?,?,?)', (account, name, hashed, stamp())).lastrowid
            db.execute('INSERT INTO verified_contacts VALUES(?,?,?)',(account,key,stamp()))
        self.verify_code(data,account,'signup',create)
        return {'message': '注册成功，请登录'}

    def login(self, data, ip='local'):
        account = str(data.get('account','')).strip().lower()
        t = stamp()
        with self.database.read() as db:
            self.check_login_block(db,account,ip,t)
            user = db.execute('SELECT * FROM users WHERE account=?',(account,)).fetchone()
        valid = user and password_ok(data.get('password',''),user['password'])
        with self.database.transaction() as db:
            self.check_login_block(db,account,ip,t)
            if valid and (current := db.execute('SELECT password FROM users WHERE id=?',(user['id'],)).fetchone()) and current[0]==user['password']:
                db.execute("UPDATE login_failures SET account='' WHERE account=?",(account,))
                token = secrets.token_urlsafe(32)
                db.execute('INSERT INTO sessions(token,user_id,expires,last_seen) VALUES(?,?,?,?)',(token,user['id'],stamp(now()+timedelta(hours=12)),t))
                return {'token':token,'name':user['name']}
            db.execute('INSERT INTO login_failures VALUES(?,?,?)',(account,ip,t))
            last_block=db.execute("SELECT until FROM login_blocks WHERE kind='account' AND subject=?",(account,)).fetchone()
            failures=db.execute('SELECT COUNT(*) FROM login_failures WHERE account=? AND created>=?',(account,last_block[0] if last_block else '')).fetchone()[0]
            ip_failures=db.execute('SELECT COUNT(*) FROM login_failures WHERE ip=? AND created>?',(ip,stamp(now()-timedelta(minutes=15)))).fetchone()[0]
            for kind,subject,count,limit in [('account',account,failures,5),('ip',ip,ip_failures,50)]:
                if count>=limit:
                    db.execute('INSERT OR REPLACE INTO login_blocks VALUES(?,?,?)',(kind,subject,stamp(now()+timedelta(minutes=15))))
        raise DomainError('UNAUTHENTICATED','账号或密码错误',401)

    def check_login_block(self, db, account, ip, t):
        blocked = db.execute("SELECT 1 FROM login_blocks WHERE until>? AND ((kind='account' AND subject=?) OR (kind='ip' AND subject=?))",(t,account,ip)).fetchone()
        require(not blocked,'登录尝试过多，请15分钟后重试','RATE_LIMITED',429)

    def reset(self, data):
        hashed = password_hash(data.get('password'))
        account = str(data.get('account','')).strip().lower()
        def reset_verified(db):
            user = db.execute('SELECT user_id FROM verified_contacts WHERE account=? UNION SELECT id FROM users WHERE account=?',(account,account)).fetchone()
            require(user,'验证码无效或已过期')
            self.replace_password(db,user[0],hashed)
        self.verify_code(data,account,'reset',reset_verified)
        return {'message': '密码已重置，所有旧会话已失效'}

    def replace_password(self, db, user_id, hashed):
        db.execute('UPDATE users SET password=? WHERE id=?',(hashed,user_id))
        db.execute('DELETE FROM sessions WHERE user_id=?',(user_id,))
        db.execute('DELETE FROM login_blocks WHERE kind=\'account\' AND subject=(SELECT account FROM users WHERE id=?)',(user_id,))
        db.execute("UPDATE login_failures SET account='' WHERE account=(SELECT account FROM users WHERE id=?)",(user_id,))
        db.execute("UPDATE verification_codes SET used=1 WHERE purpose='reset' AND account IN (SELECT account FROM verified_contacts WHERE user_id=? UNION SELECT account FROM users WHERE id=?)",(user_id,user_id))

    def update_contact(self, user, data, request):
        account = str(data.get('account','')).strip().lower()
        def bind(db):
            current = row(db,'users',user['id'])
            require(current['active'] and password_ok(data.get('password'),current['password']), '请重新验证账号密码','FORBIDDEN',403)
            bound = db.execute('SELECT user_id FROM verified_contacts WHERE account=? UNION SELECT id FROM users WHERE account=?',(account,account)).fetchall()
            require(all(record[0]==current['id'] for record in bound),'账号已存在','CONFLICT',409)
            db.execute('INSERT OR IGNORE INTO verified_contacts VALUES(?,?,?)',(account,current['id'],stamp()))
            if data.get('primary') is True:
                db.execute('UPDATE users SET account=? WHERE id=?',(account,current['id']))
            self.audit(db,current,'update_contact','users',current['id'],'验证并更新联系方式',request)
        self.verify_code(data,account,f'contact:{user["id"]}',bind)
        return {'message':'联系方式已验证'}

    def tick(self, context=None):
        if context is None:
            context = {'request_id':'scheduler-'+secrets.token_hex(8)}
        request = context['request_id']
        with self.database.transaction() as db:
            current = now()
            t = stamp(current)
            db.execute("DELETE FROM login_failures WHERE account='' AND created<=?",(stamp(current-timedelta(minutes=15)),))
            db.execute('DELETE FROM verification_codes WHERE created<=?',(stamp(current-timedelta(hours=1)),))
            db.execute('DELETE FROM sessions WHERE expires<=?',(t,))
            before=db.total_changes
            system={'id':0,'role':'system'}
            for a in db.execute("SELECT id,status,end FROM activities WHERE (status='published' AND start<=?) OR (status='running' AND end<=?)",(t,t)).fetchall():
                context.update(object_type='activities',object_id=a['id'])
                final='ended' if a['end']<=t else 'running'
                db.execute('UPDATE activities SET status=? WHERE id=?',(final,a['id']))
                self.audit(db,system,'activity_clock','activities',a['id'],json.dumps({'before':a['status'],'after':final}),request)
            for r in db.execute("SELECT * FROM reservations WHERE status='reserved' AND start<=?",(t,)).fetchall():
                context.update(object_type='reservations',object_id=r['id'])
                if current >= pickup_deadline(r):
                    db.execute("UPDATE reservations SET status='cancelled',note='取用超时自动取消' WHERE id=?", (r['id'],))
                    self.reservation_event(db,system,'cancel',request,r['id'],'取用超时')
                    self.notify(db, r['user_id'], f"预约 #{r['id']} 取用超时已取消")
                    self.audit(db,system,'pickup_timeout','reservations',r['id'],'reserved → cancelled',request)
            for r in db.execute("SELECT * FROM reservations WHERE status IN ('borrowed','overdue') AND received IS NULL AND end<?", (t,)).fetchall():
                context.update(object_type='reservations',object_id=r['id'])
                if r['status']!='overdue':
                    db.execute("UPDATE reservations SET status='overdue' WHERE id=?", (r['id'],))
                    self.audit(db,system,'loan_overdue','reservations',r['id'],'borrowed → overdue',request)
                    self.notify(db,r['user_id'],f"预约 #{r['id']} 逾期未归还")
                self.violation(db, r['user_id'], 'overdue', r['id'], r['end'], '超过应还时间仍未归还', 'effective')
                self.risk(db, r['equipment_id'], '前序借用逾期，存在交付风险')
            for expired in db.execute("SELECT DISTINCT user_id FROM restrictions WHERE revoked=0 AND settled=0 AND end<=?",(t,)).fetchall():
                context.update(object_type='users',object_id=expired['user_id'])
                self.roll_restrictions(db,expired['user_id'])
            if db.total_changes>before:
                self.audit(db,system,'scheduler_tick','system',0,'时钟推进、超时取消与逾期核定',request)
        try:
            self.deliver_notifications()
        except Exception:
            logging.exception('Notification delivery failed; queued messages will retry')

    def run_scheduler(self):
        with self.scheduler_lock:
            return self._run_scheduler()

    def _run_scheduler(self):
        context = {'request_id':'scheduler-'+secrets.token_hex(8),'object_type':'system','object_id':0}
        try:
            self.tick(context)
        except Exception as error:
            request = context['request_id']
            kind,key,reason = context['object_type'],context['object_id'],type(error).__name__
            logging.exception('Scheduler failed: %s',request)
            with self.database.transaction() as db:
                db.execute("""INSERT OR REPLACE INTO scheduled_failures(task,request_id,created,reason,object_type,object_id)
                              VALUES('state',?,?,?,?,?)""",(request,stamp(),reason,kind,key))
                self.audit(db,{'id':0,'role':'system'},'scheduler_tick',kind,key,reason,request,result='failure')
            return False
        with self.database.read() as db:
            failed = db.execute("SELECT * FROM scheduled_failures WHERE task='state'").fetchone()
        if failed:
            with self.database.transaction() as db:
                self.audit(db,{'id':0,'role':'system'},'scheduler_tick',failed['object_type'] or 'system',
                           failed['object_id'] or 0,'恢复状态更新：'+failed['request_id'],context['request_id'])
                db.execute("DELETE FROM scheduled_failures WHERE task='state'")
        return True

    def risk(self, db, equipment_id, message):
        for r in db.execute("SELECT * FROM reservations WHERE equipment_id=? AND status='reserved'", (equipment_id,)).fetchall():
            if r['risk'] != message:
                db.execute('UPDATE reservations SET risk=? WHERE id=?', (message, r['id']))
                self.notify(db, r['user_id'], f"预约 #{r['id']}：{message}")
                self.notify(db, row(db, 'equipment', equipment_id)['owner_id'], f"预约 #{r['id']}：{message}")

    def clear_risk(self, db, equipment_id):
        equipment=row(db,'equipment',equipment_id)
        blocked=db.execute("SELECT 1 FROM reservations WHERE equipment_id=? AND (status='overdue' OR (status='borrowed' AND (received IS NOT NULL OR end<?)))",(equipment_id,stamp())).fetchone()
        if equipment['status']=='active' and not equipment['locked'] and not blocked:
            for r in db.execute("SELECT id,user_id,term_issue FROM reservations WHERE equipment_id=? AND status='reserved' AND COALESCE(risk,'')!=''",(equipment_id,)).fetchall():
                db.execute('UPDATE reservations SET risk=term_issue WHERE id=?',(r['id'],))
                if not r['term_issue']:
                    self.notify(db,r['user_id'],f"预约 #{r['id']}：交付风险已解除")

    def failed_operation(self, user, action, code, request, data=None):
        # Keep route names, fixed error codes and numeric object identifiers.
        kind = 'request'
        key = None
        if data and action.startswith('/api/commands/'):
            command = action.rsplit('/',1)[-1]
            kinds = {
                'submit_activity':'activities','review_activity':'activities','unpublish_activity':'activities',
                'cancel_activity':'activities','register':'activities','change_capacity':'activities',
                'review_capacity':'capacity_requests','cancel_registration':'registrations',
                'request_cancellation':'registrations','review_cancellation':'cancellation_requests',
                'checkin':'registrations','complete_registration':'registrations','report_absence':'registrations',
                'review_equipment':'equipment','submit_equipment':'equipment','equipment_state':'equipment',
                'lock_equipment':'equipment','borrow':'reservations','receive_return':'reservations',
                'return':'reservations','cancel_reservation':'reservations','report_damage':'reservations',
                'review_violation':'violations','classify_violation':'violations','appeal':'violations',
                'review_appeal':'appeals','manage_user':'users','confirm_transfer':'transfers',
                'approve_transfer':'transfers',
            }
            candidate = data.get('id')
            if command in kinds and type(candidate) is int and 0<candidate<2**63:
                kind,key = kinds[command],candidate
        with self.database.transaction() as db:
            db.execute('INSERT INTO audit(actor_id,role,created,action,object_type,object_id,request_id,summary,result) VALUES(?,?,?,?,?,?,?,?,?)',
                       (user['id'] if user else None,user['role'] if user else 'anonymous',stamp(),action[:100],kind,key,request,code,'failure'))

    def violation(self, db, user_id, kind, object_id, event, evidence, status):
        exists = db.execute('SELECT id FROM violations WHERE kind=? AND object_id=?', (kind, object_id)).fetchone()
        if exists:
            return exists['id']
        key = db.execute('INSERT INTO violations(user_id,kind,object_id,event_time,evidence,status,notified) VALUES(?,?,?,?,?,?,?)', (user_id, kind, object_id, event, evidence, status, stamp())).lastrowid
        self.notify(db, user_id, f'违规记录 #{key}：{kind}，状态 {status}，首次查看详情后开始计算申诉期')
        if status == 'effective':
            self.restrict(db, user_id)
        return key

    def restrict(self, db, user_id):
        t = stamp()
        if db.execute('SELECT 1 FROM restrictions WHERE user_id=? AND revoked=0 AND end>?', (user_id, t)).fetchone():
            return
        records = db.execute("SELECT id FROM violations WHERE user_id=? AND status='effective' AND used=0 AND event_time>? AND event_time<=? ORDER BY event_time,id LIMIT 3", (user_id, stamp(now()-timedelta(days=30)), t)).fetchall()
        if len(records) >= 3:
            ids = [v['id'] for v in records]
            db.execute('INSERT INTO restrictions(user_id,start,end,basis) VALUES(?,?,?,?)', (user_id, stamp(), stamp(now()+timedelta(days=30)), json.dumps(ids)))
            db.executemany('UPDATE violations SET used=1 WHERE id=?', [(i,) for i in ids])
            self.notify(db, user_id, '30天内有效违规达到3次，暂停新增业务30天')

    def roll_restrictions(self, db, user_id):
        # Mark each normally ended round once. A revocation is a separate exit.
        expired = db.execute('UPDATE restrictions SET settled=1 WHERE user_id=? AND revoked=0 AND settled=0 AND end<=?',(user_id,stamp()))
        if expired.rowcount:
            self.restrict(db,user_id)

    def revoke_violation(self, db, violation):
        db.execute("UPDATE violations SET status='revoked' WHERE id=?",(violation['id'],))
        for restriction in db.execute('SELECT * FROM restrictions WHERE user_id=? AND revoked=0 AND end>?',(violation['user_id'],stamp())).fetchall():
            basis = json.loads(restriction['basis'])
            if violation['id'] in basis and sum(row(db,'violations',key)['status']=='effective' for key in basis)<3:
                db.execute('UPDATE restrictions SET revoked=1 WHERE id=?',(restriction['id'],))

    def save_evidence(self, db, user, kind, key, values):
        if not values:
            return
        require(isinstance(values,list) and len(values)<=3,'每份申请或报损最多可上传3张图片')
        count = db.execute('SELECT COUNT(*) FROM evidence_files WHERE kind=? AND object_id=?',(kind,key)).fetchone()[0]
        require(count+len(values)<=3,'每份申请或报损最多可上传3张图片')
        for value in values:
            try:
                content = base64.b64decode(value,validate=True)
            except (ValueError, TypeError, binascii.Error):
                raise DomainError('INVALID','图片格式无效') from None
            require(len(content)<=5*1024*1024,'单张图片不能超过5 MiB')
            media = self.image_type(content)
            require(media,'只接受 JPEG 或 PNG 图片')
            db.execute("""INSERT INTO evidence_files(id,kind,object_id,actor_id,media_type,content,created)
                          VALUES((SELECT MAX(COALESCE((SELECT MAX(id) FROM evidence_files),0),
                          COALESCE((SELECT MAX(object_id) FROM cleanup_entries WHERE kind='evidence_files'),0))+1),?,?,?,?,?,?)""",
                       (kind,key,user['id'],media,content,stamp()))

    @staticmethod
    def image_type(content):
        if content.startswith(b'\x89PNG\r\n\x1a\n'):
            offset = 8
            chunks = set()
            while offset+12<=len(content):
                length = int.from_bytes(content[offset:offset+4],'big')
                kind = content[offset+4:offset+8]
                end = offset+length+8
                if end+4>len(content) or zlib.crc32(content[offset+4:end])!=int.from_bytes(content[end:end+4],'big'):
                    break
                if not chunks and (kind!=b'IHDR' or length!=13):
                    break
                if kind==b'IEND':
                    if length==0 and end+4==len(content) and b'IDAT' in chunks:
                        return 'image/png'
                    break
                chunks.add(kind)
                offset=end+4
        if content.startswith(b'\xff\xd8\xff') and content.endswith(b'\xff\xd9') and b'\xff\xda' in content and len(content)>32:
            return 'image/jpeg'
        return None

    def evidence_permissions(self, db, kind, key):
        if kind=='appeals':
            record = row(db,'appeals',key)
            return record['user_id'],None
        if kind=='cancellation_requests':
            record = row(db,'cancellation_requests',key)
            activity = row(db,'activities',row(db,'registrations',record['registration_id'])['activity_id'])
            return record['user_id'],activity['owner_id']
        booking = row(db,'reservations',key)
        return booking['user_id'],row(db,'equipment',booking['equipment_id'])['owner_id']

    def evidence_file(self, user, key, request=None):
        with self.database.transaction() as db:
            current = row(db,'users',user['id'])
            attachment = row(db,'evidence_files',key)
            owner,leader = self.evidence_permissions(db,attachment['kind'],attachment['object_id'])
            require(current['id']==owner or (current['active'] and
                    (current['role']=='admin' or (current['role']=='leader' and current['id']==leader))),
                    '无权查看该证据','FORBIDDEN',403)
            if current['role']=='admin':
                self.audit(db,current,'view_evidence',attachment['kind'],attachment['object_id'],
                           '查看证据附件',request or secrets.token_hex(8))
            return attachment['content'],attachment['media_type']

    def note_review_close(self, db, kind, key):
        db.execute('INSERT OR REPLACE INTO review_closures VALUES(?,?,?)',(kind,key,stamp()))

    def cleanup_evidence(self, db, user, request):
        review = db.execute("SELECT value FROM settings WHERE key='course_review_closed'").fetchone()
        require(review,'请先记录课程验收复查结束时间')
        removed = []
        for evidence in db.execute('SELECT id,kind,object_id,created FROM evidence_files ORDER BY id').fetchall():
            kind,key = evidence['kind'],evidence['object_id']
            ended = self.evidence_closed_at(db,kind,key)
            if ended and now()>=max(parse(ended),parse(review[0]),parse(evidence['created']))+timedelta(days=90):
                db.execute('DELETE FROM evidence_files WHERE id=?',(evidence['id'],))
                db.execute("INSERT OR IGNORE INTO cleanup_entries(kind,object_id,created,actor_id) VALUES('evidence_files',?,?,?)",
                           (evidence['id'],stamp(),user['id']))
                removed.append(evidence['id'])
        self.audit(db,user,'cleanup_evidence','evidence_files',None,json.dumps({'attachments_removed':removed}),request)
        return {'removed':removed}

    def evidence_closed_at(self, db, kind, key):
        marker = db.execute('SELECT closed FROM review_closures WHERE kind=? AND object_id=?',(kind,key)).fetchone()
        if kind=='cancellation_requests':
            registration = row(db,'registrations',row(db,kind,key)['registration_id'])
            activity = row(db,'activities',registration['activity_id'])
            if activity['status'] not in ('cancelled','ended'):
                return None
            related = db.execute("SELECT * FROM violations WHERE kind='absence' AND object_id=?",(registration['id'],)).fetchall()
            when = activity['end']
        else:
            if kind=='appeals':
                violation = row(db,'violations',row(db,kind,key)['violation_id'])
                related = [violation]
                if violation['kind']=='absence':
                    when = row(db,'activities',row(db,'registrations',violation['object_id'])['activity_id'])['end']
                else:
                    when = row(db,'reservations',violation['object_id'])['returned']
            else:
                booking = row(db,'reservations',key)
                when = booking['returned']
                related = db.execute("SELECT * FROM violations WHERE object_id=? AND kind IN ('overdue','damage')",(key,)).fetchall()
        if not when or (kind!='reservations' and not marker):
            return None
        dates = [when,marker[0] if marker else when]
        for violation in related:
            if violation['status']=='pending':
                return None
            outcome = db.execute("SELECT a.status,c.closed FROM appeals a LEFT JOIN review_closures c ON c.kind='appeals' AND c.object_id=a.id WHERE a.violation_id=?",(violation['id'],)).fetchall()
            if any(a['status']=='pending' or not a['closed'] for a in outcome):
                return None
            dates.extend(a['closed'] for a in outcome)
            if violation['status']=='effective':
                if not violation['read_at']:
                    return None
                appeal_end = parse(violation['read_at'])+timedelta(days=7)
                if now()<=appeal_end:
                    return None
                dates.append(stamp(appeal_end))
        return max(dates)

    def cancel_linked(self, db, registration_id, actor, request):
        for r in db.execute("SELECT * FROM reservations WHERE registration_id=? AND status IN ('reserved','borrowed','overdue')", (registration_id,)).fetchall():
            if r['status'] == 'reserved':
                db.execute("UPDATE reservations SET status='cancelled',note='关联报名取消' WHERE id=?", (r['id'],))
                self.reservation_event(db,actor,'cancel',request,r['id'],'关联报名取消')
            message = f"关联报名取消：预约 #{r['id']} " + ('已取消' if r['status'] == 'reserved' else '已借出，请继续履行归还义务')
            self.notify(db, r['user_id'], message)
            self.notify(db, row(db, 'equipment', r['equipment_id'])['owner_id'], message)

    def workflow_state(self, db, uid, manager, admin):
        rules = {
            'cancellation_requests': ('JOIN registrations g ON g.id=x.registration_id JOIN activities a ON a.id=g.activity_id','x.user_id=? OR a.owner_id=? OR ?',(uid,manager,admin)),
            'capacity_requests': ('JOIN activities a ON a.id=x.activity_id','a.owner_id=? OR ?',(manager,admin)),
            'equipment_revisions': ('JOIN equipment e ON e.id=x.equipment_id','e.owner_id=? OR (? AND x.status=\'pending\')',(manager,admin)),
            'transfers': ('','x.owner_id=? OR ?',(manager,admin)),
            'replacements': ('JOIN reservations r ON r.id=x.reservation_id','r.user_id=? OR ?',(uid,admin)),
        }
        state = {name:[dict(record) for record in db.execute(f"SELECT x.* FROM {name} x {join} WHERE {where} ORDER BY (x.status IN ('draft','pending','accepted')) DESC,x.id DESC LIMIT 100",params)]
                 for name,(join,where,params) in rules.items()}
        self.attach_evidence_ids(db,'cancellation_requests',state['cancellation_requests'])
        state['independent_limit'] = self.independent_limit(db)
        if admin:
            state['scheduled_failures'] = [dict(record) for record in db.execute('SELECT * FROM scheduled_failures ORDER BY created DESC')]
            state['failed_notifications'] = [dict(record) for record in db.execute('SELECT id,created,attempts,failure FROM notification_outbox WHERE delivered=0 AND attempts>=4 ORDER BY id LIMIT 100')]
            review = db.execute("SELECT value FROM settings WHERE key='course_review_closed'").fetchone()
            state['course_review_closed'] = review[0] if review else None
        return state

    def attach_evidence_ids(self, db, kind, records):
        if not records:
            return
        by_id = {record['id']:record for record in records}
        placeholders = ','.join('?' for _ in by_id)
        for evidence in db.execute(f'SELECT id,object_id FROM evidence_files WHERE kind=? AND object_id IN ({placeholders}) ORDER BY id',(kind,*by_id)):
            by_id[evidence['object_id']].setdefault('evidence_files',[]).append(evidence['id'])

    def batch_summaries(self, db, user_id):
        groups = {}
        records = db.execute("""SELECT batch,status,received,COUNT(*) AS count FROM
                                (SELECT batch,status,received IS NOT NULL AS received FROM reservations WHERE user_id=? AND batch IS NOT NULL)
                                GROUP BY batch,status,received""",(user_id,))
        for record in records:
            counts = groups.setdefault(record['batch'],{})
            status = loan_status(record)
            counts[status] = counts.get(status,0)+record['count']
        return {batch:loan_summary(counts) for batch,counts in groups.items()}

    def my_equipment(self, user, query):
        view = query.get('view', 'active')
        offset = int(query.get('offset', 0))
        require(view in ('active','history') and offset >= 0, '借还列表参数无效')
        limit = 20
        with self.database.read() as db:
            uid = user['id']
            grouped = {}
            for record in db.execute(
                'SELECT id,batch,status,start,end,received,returned FROM reservations WHERE user_id=?', (uid,)
            ):
                key = f"batch-{record['batch']}" if record['batch'] else f"loan-{record['id']}"
                grouped.setdefault(key, []).append(record)
            groups = []
            for key, items in grouped.items():
                counts = {}
                for item in items:
                    status = loan_status(item)
                    counts[status] = counts.get(status, 0) + 1
                summary = loan_summary(counts)
                status = summary['status']
                if (status in LOAN_PRIORITY) != (view == 'active'):
                    continue
                if view == 'active':
                    focus = min((item for item in items if loan_status(item)==status),
                                key=lambda item: (self.loan_due(item), item['id']))
                    order = (LOAN_PRIORITY.index(status), self.loan_due(focus), focus['id'])
                else:
                    focus = max(items, key=lambda item: (item['returned'] or item['end'], item['id']))
                    order = (-parse(focus['returned'] or focus['end']).timestamp(), -focus['id'])
                groups.append((order, {'id':key, 'focus_id':focus['id'], **summary},
                               [item['id'] for item in items]))
            groups.sort(key=lambda entry: entry[0])
            selected = groups[offset:offset+limit]
            ids = [rid for _,_,members in selected for rid in members]
            loans = {}
            for i in range(0, len(ids), 400):
                loans.update(self.loan_details(db, uid, ids[i:i+400]))
            return {
                'server_time':stamp(),
                'groups':[{**group, 'items':[loans[rid] for rid in members]} for _,group,members in selected],
                'pagination':{'offset':offset, 'limit':limit, 'total':len(groups), 'has_more':offset+limit<len(groups)}
            }

    @staticmethod
    def loan_due(item):
        status = loan_status(item)
        if status == 'reserved':
            return stamp(pickup_deadline(item))
        return item['received'] if status == 'pending_inspection' else item['end']

    def loan_details(self, db, uid, ids):
        placeholders = ','.join('?' for _ in ids)
        rows = [dict(item) for item in db.execute(
            f'SELECT r.*, e.name AS equipment_name FROM reservations r JOIN equipment e ON e.id=r.equipment_id '
            f'WHERE r.user_id=? AND r.id IN ({placeholders})', (uid,*ids)
        )]
        loans = {item['id']:item for item in rows}
        self.attach_evidence_ids(db,'reservations',rows)
        for item in rows:
            item['phase'] = loan_status(item)
            item['handover'] = json.loads(item['terms']) if item['terms'] else {}
            item['pickup_deadline'] = stamp(pickup_deadline(item))
            # Older records only backfilled from the inspection timestamp have no receipt log.
            item['return_timing'] = None
            if item['received'] and item['received_logged']:
                item['return_timing'] = 'late' if parse(item['received']) > parse(item['end']) else 'on_time'
        for event in db.execute(
            f"SELECT reservation_id,actor_id,action,created,detail FROM reservation_events WHERE reservation_id IN ({placeholders}) "
            "AND action IN ('cancel','report_damage') ORDER BY id", ids
        ):
            item = loans[event['reservation_id']]
            if event['action']=='report_damage':
                item['damage_reported'] = event['created']
            else:
                item['cancellation_reason'] = {
                    '取用超时':'pickup_timeout','关联报名取消':'activity_cancelled','交付异常取消':'handover_cancelled'
                }.get(event['detail'], 'user_cancelled' if event['actor_id']==uid else 'handover_cancelled')
                item['cancelled_at'] = event['created']
        for violation in db.execute(
            f"SELECT id,kind,status,object_id FROM violations WHERE user_id=? "
            f"AND kind IN ('damage','overdue') AND object_id IN ({placeholders})", (uid,*ids)
        ):
            loans[violation['object_id']].setdefault('violations',{})[violation['kind']] = dict(violation)
        for proposal in db.execute(
            f"SELECT * FROM replacements WHERE status='pending' AND reservation_id IN ({placeholders}) "
            "ORDER BY id", ids
        ):
            item = loans[proposal['reservation_id']]
            if item['status']=='reserved':
                item['replacement'] = dict(proposal)
        return loans

    def enrolled(self, db, activity_id):
        return db.execute(f'SELECT COUNT(*) FROM registrations WHERE activity_id=? AND status IN {ACTIVE_REGISTRATIONS}',(activity_id,)).fetchone()[0]

    def independent_limit(self, db):
        value = db.execute("SELECT value FROM settings WHERE key='independent_limit'").fetchone()
        return int(value[0]) if value else 168

    def reservation_event(self, db, actor, action, request, booking_id=None, detail=None):
        db.execute('INSERT OR IGNORE INTO reservation_events(reservation_id,actor_id,action,request_id,created,detail) VALUES(?,?,?,?,?,?)',
                   (booking_id,actor['id'],action,request,stamp(),detail))

    def operation(self, user, token):
        with self.database.read() as db:
            result = db.execute('SELECT result FROM operations WHERE user_id=? AND (token=? OR request_id=?) ORDER BY token=? DESC',
                                (user['id'],token,token,token)).fetchone()
        require(result,'未找到此操作的处理结果','NOT_FOUND',404)
        return json.loads(result['result'])

    def close_cancellations(self, db, registration_id, reason):
        for request in db.execute("SELECT id,user_id FROM cancellation_requests WHERE registration_id=? AND status='pending'",(registration_id,)).fetchall():
            db.execute("UPDATE cancellation_requests SET status='closed',decision=? WHERE id=?",(reason,request['id']))
            self.note_review_close(db,'cancellation_requests',request['id'])
            self.notify(db,request['user_id'],f"例外取消申请 #{request['id']} 已关闭：{reason}")

    def cancel_registration(self, db, registration, actor, request, reason):
        key = registration['id']
        db.execute("UPDATE registrations SET status='cancelled' WHERE id=?",(key,))
        self.cancel_linked(db,key,actor,request)
        self.notify(db,registration['user_id'],f'报名 #{key} 已取消：{reason}')

    def snapshot(self, user, paging=None):
        with self.snapshot_lock:
            return self._snapshot(user,paging or {})

    def _snapshot(self, user, paging):
        with self.database.read() as db:
            user = row(db, 'users', user['id'])
            uid = user['id']
            admin = user['role'] == 'admin' and bool(user['active'])
            manager = uid if user['role'] == 'leader' and user['active'] else -1
            page_limit=int(paging.get('limit',50));require(1<=page_limit<=500,'分页大小须为1至500')
            offsets={name:int(paging.get(name+'_offset',0)) for name in ('activities','equipment','registrations','reservations','violations','appeals','notifications','restrictions','users')}
            require(all(v>=0 for v in offsets.values()),'分页位置无效')
            activity_clause="(a.status NOT IN ('draft','pending') OR a.owner_id=? OR ?) AND (? OR EXISTS (SELECT 1 FROM registrations g WHERE g.activity_id=a.id AND g.user_id=?))"
            activity_params=(manager,admin,user['active'],uid)
            activity_total=db.execute('SELECT COUNT(*) FROM activities a WHERE '+activity_clause,activity_params).fetchone()[0]
            activities = [dict(x) for x in db.execute(f"""SELECT a.*,u.name AS owner_name,
                (SELECT COUNT(*) FROM registrations r WHERE r.activity_id=a.id AND r.status IN {ACTIVE_REGISTRATIONS}) AS enrolled,
                ({CAN_UNPUBLISH}) AS can_unpublish
                FROM activities a JOIN users u ON u.id=a.owner_id WHERE {activity_clause}
                ORDER BY a.id LIMIT ? OFFSET ?""",(manager,stamp(),*activity_params,page_limit,offsets['activities']))]
            equipment_clause="? AND (e.status NOT IN ('draft','pending') OR e.owner_id=? OR ?)";equipment_params=(user['active'],manager,admin)
            equipment_total=db.execute('SELECT COUNT(*) FROM equipment e WHERE '+equipment_clause,equipment_params).fetchone()[0]
            equipment = [dict(x) for x in db.execute('SELECT e.*,u.name AS owner_name FROM equipment e JOIN users u ON u.id=e.owner_id WHERE '+equipment_clause+' ORDER BY e.id LIMIT ? OFFSET ?',(*equipment_params,page_limit,offsets['equipment']))]
            registration_clause='r.user_id=? OR a.owner_id=? OR ?';registration_params=(uid,manager,admin)
            registration_total=db.execute('SELECT COUNT(*) FROM registrations r JOIN activities a ON a.id=r.activity_id WHERE '+registration_clause,registration_params).fetchone()[0]
            registrations = [dict(x) for x in db.execute('SELECT r.*,u.name AS user_name,a.title,a.place AS activity_place,a.start AS activity_start,a.end AS activity_end FROM registrations r JOIN users u ON u.id=r.user_id JOIN activities a ON a.id=r.activity_id WHERE '+registration_clause+' ORDER BY r.id DESC LIMIT ? OFFSET ?',(*registration_params,page_limit,offsets['registrations']))]
            reservation_filter='1' if admin else 'r.user_id=?'
            reservation_params=[] if admin else [uid]
            if manager!=-1:
                reservation_filter="r.id IN (SELECT id FROM reservations WHERE user_id=? UNION SELECT r3.id FROM reservations r3 JOIN equipment e3 ON e3.id=r3.equipment_id WHERE e3.owner_id=? UNION SELECT r4.id FROM reservations r4 JOIN registrations g ON g.id=r4.registration_id JOIN activities a ON a.id=g.activity_id WHERE a.owner_id=?)"
                reservation_params=[uid,manager,manager]
            reservation_offset=int(paging.get('reservations_offset',0))
            require(0<=reservation_offset,'分页位置无效')
            reservation_total=db.execute('SELECT COUNT(*) FROM reservations r WHERE '+reservation_filter,reservation_params).fetchone()[0]
            reservations=[dict(x) for x in db.execute('SELECT r.*,u.name AS user_name,e.name AS equipment_name,e.owner_id FROM reservations r JOIN users u ON u.id=r.user_id JOIN equipment e ON e.id=r.equipment_id WHERE '+reservation_filter+' ORDER BY r.id LIMIT ? OFFSET ?',(*reservation_params,page_limit,reservation_offset))]

            visible=[]
            for r in reservations:
                if r['user_id']==uid or admin or r['owner_id']==manager:
                    visible.append(r)
                elif manager!=-1:
                    visible.append({k:r[k] for k in ('id','registration_id','equipment_id','equipment_name','status','risk','start','end')})
            reservations=visible
            self.attach_evidence_ids(db,'reservations',[r for r in reservations if 'user_id' in r])
            result = {'user': {k:user[k] for k in ('id','name','account','role','active')}, 'activities': activities, 'equipment': equipment, 'registrations': registrations, 'reservations': reservations, 'server_time':stamp()}
            for booking in reservations:
                if (booking.get('user_id')==uid or booking.get('owner_id')==manager) and booking['status']=='reserved':
                    booking['pickup_deadline'] = stamp(pickup_deadline(booking))
                if booking.get('terms'):
                    booking['handover'] = json.loads(booking['terms'])
                if booking.get('received') and booking['status']=='borrowed':
                    booking['pending_inspection'] = True
            result.update(self.workflow_state(db,uid,manager,admin))
            result['batches'] = self.batch_summaries(db,uid)
            result['reminder_preference'] = db.execute("SELECT 1 FROM settings WHERE key=?",(f'mute_reminders:{uid}',)).fetchone() is None
            important_keys = ','.join('?' for _ in IMPORTANT_NOTIFICATIONS)
            unread = db.execute(f'SELECT COUNT(*) AS total, COUNT(CASE WHEN message_key IN ({important_keys}) THEN 1 END) AS important '
                                'FROM notifications WHERE user_id=? AND read=0',(*IMPORTANT_NOTIFICATIONS,uid)).fetchone()
            result['important_unread'] = unread['important']
            result['other_unread'] = unread['total'] - unread['important']
            if admin or manager!=-1:
                clause = '1' if admin else 'e.owner_id=?'
                params = () if admin else (manager,)
                result['due_soon'] = [dict(record) for record in db.execute(f"""SELECT r.id,r.end,e.name FROM reservations r JOIN equipment e ON e.id=r.equipment_id
                    WHERE {clause} AND r.status='borrowed' AND r.received IS NULL AND r.end>=? AND r.end<=? ORDER BY r.end,r.id LIMIT 100""",
                    (*params,stamp(),stamp(now()+timedelta(hours=24))))]
            result['momentum']={
                'open_activities':db.execute("SELECT COUNT(*) FROM activities WHERE status='published' AND start>?",(stamp(),)).fetchone()[0] if user['active'] else 0,
                'active_equipment':db.execute("SELECT COUNT(*) FROM equipment WHERE status='active' AND locked=0").fetchone()[0] if user['active'] else 0,
                'active_registrations':db.execute("SELECT COUNT(*) FROM registrations WHERE user_id=? AND status IN ('registered','checked_in')",(uid,)).fetchone()[0],
                'pickup_reservations':db.execute("SELECT COUNT(*) FROM reservations WHERE user_id=? AND status='reserved'",(uid,)).fetchone()[0]
            }
            result_totals={'activities':activity_total,'equipment':equipment_total,'registrations':registration_total,'reservations':reservation_total}
            for table in ('violations','appeals','notifications','restrictions'):
                where='' if admin and table!='notifications' else ' WHERE user_id=?'
                params=() if not where else (uid,)
                result_totals[table]=db.execute(f'SELECT COUNT(*) FROM {table}'+where,params).fetchone()[0]
                result[table] = [dict(x) for x in db.execute(f'SELECT * FROM {table}'+where+' ORDER BY id DESC LIMIT ? OFFSET ?',(*params,page_limit,offsets[table]))]
            for notification in result['notifications']:
                notification['important'] = notification['message_key'] in IMPORTANT_NOTIFICATIONS
            current_time = stamp()
            result['active_restrictions'] = [dict(record) for record in db.execute(
                'SELECT start,end FROM restrictions WHERE user_id=? AND revoked=0 AND start<=? AND end>? ORDER BY end',
                (uid,current_time,current_time))]
            self.attach_evidence_ids(db,'appeals',result['appeals'])
            if admin:
                result_totals['users']=db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
                result['users'] = [dict(x) for x in db.execute('SELECT id,name,role,active,created FROM users ORDER BY id DESC LIMIT ? OFFSET ?',(page_limit,offsets['users']))]
            pagination={}
            for name,records in list(result.items()):
                if not isinstance(records,list) or name not in offsets:continue
                offset=offsets.get(name,0)
                total=result_totals.get(name,len(records))
                pagination[name]={'offset':offset,'limit':page_limit,'total':total,'has_more':offset+page_limit<total}
            result['pagination']=pagination
            return result

    def logout(self, token):
        with self.database.transaction() as db:
            db.execute('DELETE FROM sessions WHERE token=?', (token,))

    def activity_detail(self, user, activity_id):
        with self.database.read() as db:
            user=row(db,'users',user['id']);activity=row(db,'activities',activity_id)
            if not user['active']:
                require(db.execute('SELECT 1 FROM registrations WHERE activity_id=? AND user_id=?',(activity_id,user['id'])).fetchone(),'无权限','FORBIDDEN',403)
            else:
                require(activity['status'] not in ('draft','pending') or user['role']=='admin' or activity['owner_id']==user['id'],'无权限','FORBIDDEN',403)
            activity['owner_name']=row(db,'users',activity['owner_id'])['name']
            activity['enrolled']=self.enrolled(db,activity_id)
            activity['can_unpublish'] = user['active'] and user['role']=='leader' and bool(
                db.execute(f'SELECT 1 FROM activities a WHERE a.id=? AND {CAN_UNPUBLISH}',
                           (activity['id'],user['id'],stamp())).fetchone())
            return activity

    def initialize_admin(self, account, name, password):
        account=account.strip().lower()
        require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',account),'管理员账号须为邮箱')
        require(1<=len(name.strip())<=40,'请输入姓名（最多40字）')
        hashed=password_hash(password)
        with self.database.transaction() as db:
            require(not db.execute("SELECT 1 FROM users WHERE role='admin'").fetchone(),'管理员已初始化','CONFLICT',409)
            key=db.execute("INSERT INTO users(account,name,password,role,created) VALUES(?,?,?,'admin',?)",(account,name.strip(),hashed,stamp())).lastrowid
            db.execute('INSERT INTO verified_contacts VALUES(?,?,?)',(account,key,stamp()))
            self.audit(db,{'id':key,'role':'admin'},'initialize_admin','users',key,'本机交互式初始化','bootstrap')
        return key

    def contact(self, user, registration_id, reason, request, reservation_id=None):
        require(isinstance(reason,str) and 3<=len(reason.strip())<=200,'查看联系方式须提供3至200字业务理由')
        with self.database.transaction() as db:
            user=row(db,'users',user['id'])
            if reservation_id:
                record=row(db,'reservations',reservation_id)
                equipment=row(db,'equipment',record['equipment_id'])
                self.admin(user) if user['role']=='admin' else self.owner(user,equipment)
                require(record['status'] in ('reserved','borrowed','overdue'),'仅可联系未完成交接的借用人')
                kind,key='reservations',reservation_id
            else:
                record=row(db,'registrations',registration_id)
                activity=row(db,'activities',record['activity_id'])
                self.admin(user) if user['role']=='admin' else self.owner(user,activity)
                require(record['status'] in ('registered','checked_in','completed') and activity['status'] in ('published','running'),
                        '仅可联系当前负责活动的有效报名者')
                kind,key='registrations',registration_id
            account=row(db,'users',record['user_id'])['account']
            self.audit(db,user,'view_contact',kind,key,'业务联系：'+reason.strip(),request)
            return {'account':account}

    def roster(self, user, activity_id, request):
        with self.database.transaction() as db:
            user=row(db,'users',user['id'])
            activity=row(db,'activities',activity_id)
            self.owner(user,activity)
            result=[]
            for r in db.execute("SELECT u.name,u.account,r.status FROM registrations r JOIN users u ON u.id=r.user_id WHERE r.activity_id=? AND r.status!='cancelled' ORDER BY r.id",(activity_id,)):
                account=r['account']
                masked=account[:2]+'***'+(('@'+account.split('@')[-1]) if '@' in account else account[-2:])
                result.append([r['name'],masked,r['status']])
            self.audit(db,user,'export_roster','activities',activity_id,'导出脱敏名单',request)
            return result

    def availability(self, user, filters):
        start,end=parse(filters.get('start')),parse(filters.get('end'))
        require(now()<=start<end,'查询区间须在未来且开始早于结束')
        with self.database.read() as db:
            require(row(db,'users',user['id'])['active'],'账号已停用','FORBIDDEN',403)
            candidates = db.execute("SELECT e.* FROM equipment e WHERE e.status='active' AND e.locked=0 AND (?='' OR e.type=?) AND e.available_from<=? AND e.available_to>=? ORDER BY e.id",(filters.get('type',''),filters.get('type',''),stamp(start),stamp(end))).fetchall()
            current = now()
            return [dict(e) for e in candidates if service_at(equipment_terms(e),start) and service_at(equipment_terms(e),end)
                    and not self.booking_conflict(db,e['id'],start,end,current)]

    def booking_conflict(self, db, equipment_id, start, end, current):
        records = db.execute("""SELECT * FROM reservations WHERE equipment_id=? AND
                             (status='overdue' OR (status='borrowed' AND (received IS NOT NULL OR end<?))
                              OR (status IN ('reserved','borrowed') AND start<? AND end>?))""",
                             (equipment_id,stamp(current),stamp(end),stamp(start)))
        return any(record['status']!='reserved' or current<pickup_deadline(record) for record in records)

    def validate_booking(self, db, equipment, start, end, current):
        require(equipment['status']=='active','装备不在役','MAINTENANCE' if equipment['status']=='maintenance' else 'UNAVAILABLE',409)
        require(not equipment['locked'],'装备已临时锁定','LOCKED',409)
        terms = equipment_terms(equipment)
        require(service_at(terms,start) and service_at(terms,end),'取用或应还时间超出装备服务时段','SERVICE_WINDOW',409)
        require(not self.booking_conflict(db,equipment['id'],start,end,current),'装备时段冲突或前次借用尚未验收','CONFLICT',409)
        return json.dumps(terms,ensure_ascii=False)

    def capacity_command(self, db, user, action, data, request):
        key = data.get('id')
        proposal = row(db,'capacity_requests',key) if action=='review_capacity' else None
        activity = row(db,'activities',proposal['activity_id'] if proposal else key)
        require(activity['status']=='published' and now()<parse(activity['start']),'仅能调整未开始的已发布活动名额')
        next_capacity = activity['capacity']
        if proposal:
            self.admin(user)
            require(user['id']!=proposal['submitted_by'],'不能审核本人提交的名额申请','FORBIDDEN',403)
            require(proposal['status']=='pending' and str(data.get('reason','')).strip(),'须填写待审批申请的处理理由')
            approved = data.get('approve') is True
            if approved:
                require(proposal['capacity']<activity['capacity'] and proposal['capacity']>=self.enrolled(db,activity['id']),'调整后名额不得低于有效报名人数','CONFLICT',409)
                next_capacity = proposal['capacity']
                db.execute('UPDATE activities SET capacity=? WHERE id=?',(next_capacity,activity['id']))
            db.execute('UPDATE capacity_requests SET status=?,reason=? WHERE id=?',('approved' if approved else 'rejected',data['reason'],key))
            self.notify(db,activity['owner_id'],f"活动 #{activity['id']} 名额调整已处理：{data['reason']}")
            capacity = proposal['capacity']
        else:
            self.owner(user,activity)
            capacity = data.get('capacity')
            require(type(capacity) is int and 0<capacity<=2**63-1 and capacity!=activity['capacity'],'请输入不同的正整数人数上限')
            if capacity>activity['capacity']:
                db.execute('UPDATE activities SET capacity=? WHERE id=?',(capacity,key))
                next_capacity = capacity
            else:
                require(not db.execute("SELECT 1 FROM capacity_requests WHERE activity_id=? AND status='pending'",(key,)).fetchone(),'已有待审名额申请','CONFLICT',409)
                key = db.execute('INSERT INTO capacity_requests(activity_id,capacity,created,submitted_by) VALUES(?,?,?,?)',
                                 (key,capacity,stamp(),user['id'])).lastrowid
        self.audit_change(db,user,action,'activities',activity['id'],{'capacity':activity['capacity']},
                          {'capacity':next_capacity},request,requested=capacity,reason=data.get('reason'))
        return {'id':key,'message':'名额调整已处理'}

    def cancellation_command(self, db, user, action, data, request):
        key = data.get('id')
        reason = str(data.get('reason','')).strip()
        require(reason,'请填写例外取消理由')
        if action=='request_cancellation':
            r = row(db,'registrations',key)
            a = row(db,'activities',r['activity_id'])
            require(r['user_id']==user['id'],'只能申请取消本人报名','FORBIDDEN',403)
            require(r['status']=='registered' and a['status']=='published' and timedelta(0)<parse(a['start'])-now()<timedelta(hours=24),'当前报名不在例外取消申请时段')
            require(not db.execute("SELECT 1 FROM cancellation_requests WHERE registration_id=? AND status='pending'",(key,)).fetchone(),'已有待处理例外申请','CONFLICT',409)
            key = db.execute('INSERT INTO cancellation_requests(registration_id,user_id,reason,created) VALUES(?,?,?,?)',(key,user['id'],reason,stamp())).lastrowid
            self.save_evidence(db,user,'cancellation_requests',key,data.get('images'))
            self.notify(db,user['id'],f'例外取消申请 #{key} 已提交')
        else:
            self.admin(user)
            proposal = row(db,'cancellation_requests',key)
            require(user['id']!=proposal['user_id'],'不能审批本人提交的例外取消','FORBIDDEN',403)
            require(proposal['status']=='pending','仅可处理待办申请')
            r = row(db,'registrations',proposal['registration_id'])
            a = row(db,'activities',r['activity_id'])
            if r['status']!='registered' or a['status']=='cancelled' or a['aborted']:
                self.close_cancellations(db,r['id'],'报名已签到、完成或活动已终止')
            else:
                approved = data.get('approve') is True
                db.execute('UPDATE cancellation_requests SET status=?,decision=? WHERE id=?',('approved' if approved else 'rejected',reason,key))
                self.note_review_close(db,'cancellation_requests',key)
                if approved:
                    self.cancel_registration(db,r,user,request,reason)
                    db.execute("UPDATE violations SET status='revoked' WHERE kind='absence' AND object_id=? AND status='pending'",(r['id'],))
                self.notify(db,r['user_id'],f'例外取消申请 #{key} '+('已批准：' if approved else '已驳回：')+reason)
            self.audit_change(db,user,action,'cancellation_requests',key,{'status':proposal['status']},
                              {'status':row(db,'cancellation_requests',key)['status']},request,reason=reason)
            return {'id':key,'message':'例外取消申请已处理'}
        self.audit(db,user,action,'cancellation_requests',key,reason,request)
        return {'id':key,'message':'例外取消申请已处理'}

    def transfer_manifest(self, db, source, scope=None, object_id=None):
        activities = [r[0] for r in db.execute("SELECT id FROM activities WHERE owner_id=? AND status NOT IN ('ended','cancelled') ORDER BY id",(source,))]
        equipment = [r[0] for r in db.execute("SELECT id FROM equipment WHERE owner_id=? ORDER BY id",(source,))]
        if scope:
            keys = activities if scope=='activities' else equipment
            require(object_id in keys,'所选责任已经结束或已移交','CONFLICT',409)
            activities = [object_id] if scope=='activities' else []
            equipment = [object_id] if scope=='equipment' else []
        active_equipment = set(equipment)
        bookings = [r[0] for r in db.execute("""SELECT r.id,r.equipment_id FROM reservations r JOIN equipment e ON e.id=r.equipment_id
                    WHERE e.owner_id=? AND r.status IN ('reserved','borrowed','overdue') ORDER BY r.id""",(source,)) if r['equipment_id'] in active_equipment]
        return json.dumps({'activities':activities,'equipment':equipment,'reservations':bookings})

    def transfer_command(self, db, user, action, data, request):
        key = data.get('id')
        if action=='transfer':
            self.admin(user,data)
            scope = data.get('type')
            require(scope in (None,'activities','equipment'),'移交类型无效')
            source = row(db,scope,key)['owner_id'] if scope else data.get('source_id')
            target = row(db,'users',data.get('owner_id'))
            require(target['active'] and target['role']=='leader' and target['id']!=source,'接收人须为其他启用的领队')
            require(row(db,'users',source)['role']=='leader','仅能移交领队责任')
            reason = str(data.get('reason','')).strip()
            require(reason,'请说明移交原因')
            manifest = self.transfer_manifest(db,source,scope,key)
            require(any(json.loads(manifest).values()),'没有待移交的责任')
            key = db.execute('INSERT INTO transfers(source_id,owner_id,scope,object_id,manifest,reason,created) VALUES(?,?,?,?,?,?,?)',
                             (source,target['id'],scope,key,manifest,reason,stamp())).lastrowid
            self.notify(db,target['id'],f'请确认责任移交 #{key} 的清单')
        else:
            transfer = row(db,'transfers',key)
            require(transfer['status']=='pending','责任移交已处理','CONFLICT',409)
            target = row(db,'users',transfer['owner_id'])
            require(target['active'] and target['role']=='leader','接收人须为启用的现任领队')
            if action=='confirm_transfer':
                require(user['id']==target['id'],'仅接收领队可确认','FORBIDDEN',403)
                if data.get('manifest') is not None:
                    require(data['manifest']==transfer['manifest'],'清单已变更，请刷新后重新确认','CONFLICT',409)
            else:
                self.admin(user,data)
                require(transfer['confirmed'],'等候接收领队确认','CONFLICT',409)
            manifest = self.transfer_manifest(db,transfer['source_id'],transfer['scope'],transfer['object_id'])
            if manifest!=transfer['manifest']:
                db.execute('UPDATE transfers SET manifest=?,confirmed=0 WHERE id=?',(manifest,key))
                self.notify(db,target['id'],f'责任移交 #{key} 清单已变更，请重新确认')
            elif action=='confirm_transfer':
                db.execute('UPDATE transfers SET confirmed=1 WHERE id=?',(key,))
            else:
                items = json.loads(manifest)
                for table in ('activities','equipment'):
                    db.executemany(f'UPDATE {table} SET owner_id=? WHERE id=? AND owner_id=?',
                                   [(target['id'],item,transfer['source_id']) for item in items[table]])
                db.execute("UPDATE transfers SET status='approved' WHERE id=?",(key,))
                self.notify(db,target['id'],f'责任移交 #{key} 已完成')
        self.audit(db,user,action,'transfers',key,manifest,request)
        return {'id':key,'message':'责任移交已处理'}

    def equipment_command(self, db, user, action, data, request):
        key = data.get('id')
        equipment = row(db,'equipment',key) if key else None
        reason = str(data.get('reason','')).strip()
        if action=='save_equipment':
            require(user['role']=='leader','需要领队权限','FORBIDDEN',403)
            if equipment:
                self.owner(user,equipment)
            fields = {name:data.get(name,equipment.get(name) if equipment else None) for name in EQUIPMENT_FIELDS}
            require(all(isinstance(fields[name],str) and fields[name].strip() for name in EQUIPMENT_FIELDS[:7]),'请填写完整装备信息')
            start,end = (parse(fields[name]) for name in ('available_from','available_to'))
            require(start<end,'服务开始须早于结束')
            fields.update(available_from=stamp(start),available_to=stamp(end))
            opens,closes = fields['opens'],fields['closes']
            require((not opens and not closes) or (all(isinstance(value,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',value) for value in (opens,closes)) and opens!=closes),'请填写不同的每日开放和关闭时间')
            self.unique_asset(db,fields['asset'],key)
            if not equipment:
                key = db.execute('INSERT INTO equipment('+','.join(EQUIPMENT_FIELDS)+',owner_id,status) VALUES('+','.join('?' for _ in range(11))+')',
                                 (*fields.values(),user['id'],'draft')).lastrowid
            elif equipment['status'] in ('draft','pending'):
                db.execute('UPDATE equipment SET '+','.join(name+'=?' for name in EQUIPMENT_FIELDS)+",status='draft',reason=NULL,submitted_by=NULL WHERE id=?",(*fields.values(),key))
            else:
                db.execute("UPDATE equipment_revisions SET status='superseded' WHERE equipment_id=? AND status IN ('draft','pending')",(key,))
                db.execute("INSERT INTO equipment_revisions(equipment_id,details,status,created) VALUES(?,?,'draft',?)",(key,json.dumps(fields,ensure_ascii=False),stamp()))
        else:
            require(equipment,'请选择装备')
            if action=='submit_equipment':
                self.owner(user,equipment)
                if equipment['status']=='draft':
                    db.execute("UPDATE equipment SET status='pending',submitted_by=?,review_token=? WHERE id=?",(user['id'],secrets.token_urlsafe(16),key))
                else:
                    revision=db.execute("UPDATE equipment_revisions SET status='pending',submitted_by=? WHERE equipment_id=? AND status='draft'",(user['id'],key))
                    require(revision.rowcount,'没有可提交的装备资料草稿')
            elif action=='review_equipment':
                self.admin(user)
                require(reason,'请填写审核理由')
                approved = data.get('approve') is True
                revision_id = data.get('revision_id')
                if revision_id is not None:
                    revision = row(db,'equipment_revisions',revision_id)
                    require(revision['equipment_id']==key and revision['status']=='pending' and revision['submitted_by']!=user['id'],'只能审核对应的待审资料版本','CONFLICT',409)
                    if approved:
                        detail = json.loads(revision['details'])
                        self.unique_asset(db,detail['asset'],key)
                        db.execute('UPDATE equipment SET '+','.join(name+'=?' for name in EQUIPMENT_FIELDS)+',revision_id=? WHERE id=?',
                                   (*(detail[name] for name in EQUIPMENT_FIELDS),revision_id,key))
                    db.execute('UPDATE equipment_revisions SET status=?,reason=? WHERE id=?',('approved' if approved else 'rejected',reason,revision_id))
                else:
                    require(equipment['status']=='pending' and user['id'] not in (equipment['owner_id'],equipment['submitted_by']),'不可审核本人提交或非待审装备')
                    require(not equipment['review_token'] or equipment['review_token']==data.get('review_token'),'待审资料已经更新，请刷新后审核','CONFLICT',409)
                    db.execute('UPDATE equipment SET status=?,reason=?,review_token=NULL WHERE id=?',('active' if approved else 'draft',reason,key))
                self.notify(db,equipment['owner_id'],f"装备 #{key}：{'active' if approved else 'draft'}，{reason}")
            elif action=='equipment_state':
                self.owner(user,equipment)
                state=data.get('status')
                require(reason and equipment['status'] in ('active','maintenance') and state in ('active','maintenance','retired'),'请填写有效的装备状态和变更理由')
                db.execute('UPDATE equipment SET status=?,reason=? WHERE id=?',(state,reason,key))
                if state!='active':
                    self.risk(db,key,'装备维修或停用，请联系管理员取消；替换须另行征得同意')
                else:
                    self.clear_risk(db,key)
            elif action=='lock_equipment':
                self.admin(user)
                locked=data.get('locked')
                require(type(locked) is bool and reason and equipment['status'] not in ('draft','pending'),'请填写已审核装备的锁定或解锁理由')
                db.execute('UPDATE equipment SET locked=? WHERE id=?',(locked,key))
                if locked:
                    self.risk(db,key,'装备临时锁定，存在交付风险')
                else:
                    self.clear_risk(db,key)
            else:
                self.owner(user,equipment)
                booking = row(db,'reservations',data.get('reservation_id'))
                require(booking['equipment_id']==key and booking['status']=='reserved' and reason,'仅能标记本装备尚未借出的预约')
                db.execute('UPDATE reservations SET term_issue=?,risk=? WHERE id=?',(reason,reason,booking['id']))
                self.notify(db,booking['user_id'],f"预约 #{booking['id']}：原交接条件无法兑现，{reason}")
        updated = row(db,'equipment',key)
        fields = (*EQUIPMENT_FIELDS,'status','locked','revision_id')
        before = {field:equipment[field] for field in fields} if equipment else None
        after = {field:updated[field] for field in fields}
        self.audit_change(db,user,action,'equipment',key,before,after,request,
                          reason=reason,revision_id=data.get('revision_id'))
        return {'id':key,'message':'装备操作成功'}

    def unique_asset(self, db, asset, key):
        require(not db.execute('SELECT 1 FROM equipment WHERE asset=? AND id!=?',(asset,key or -1)).fetchone(),'资产编号重复','CONFLICT',409)

    def replacement_command(self, db, user, action, data, request):
        key=data.get('id')
        proposal = row(db,'replacements',key) if action!='propose_replacement' else None
        booking = row(db,'reservations',proposal['reservation_id'] if proposal else key)
        require(booking['status']=='reserved' and now()<pickup_deadline(booking),'只能协调仍在取用期限内的待取用预约')
        if action=='accept_replacement':
            require(booking['user_id']==user['id'],'只能决定本人预约的换装','FORBIDDEN',403)
            require(proposal['status']=='pending' and proposal['original_id']==booking['equipment_id'],'换装提议已处理或变更','CONFLICT',409)
            approved = data.get('approve') is True
            db.execute('UPDATE replacements SET status=? WHERE id=?',('accepted' if approved else 'rejected',key))
        else:
            self.admin(user)
            equipment=row(db,'equipment',proposal['equipment_id'] if proposal else data.get('equipment_id'))
            require(equipment['id']!=booking['equipment_id'],'请选择其他装备')
            if proposal:
                require(proposal['status']=='accepted' and proposal['original_id']==booking['equipment_id'],'换装前须取得用户对此装备的同意','CONFLICT',409)
                terms=self.validate_booking(db,equipment,parse(booking['start']),parse(booking['end']),now())
                db.execute('UPDATE reservations SET equipment_id=?,terms=?,risk=NULL,term_issue=NULL WHERE id=?',(equipment['id'],terms,booking['id']))
                db.execute("UPDATE replacements SET status='applied' WHERE id=?",(key,))
                db.execute("UPDATE replacements SET status='closed' WHERE id!=? AND reservation_id=? AND status IN ('pending','accepted')",(key,booking['id']))
                self.notify(db,booking['user_id'],f"预约 #{booking['id']} 已完成换装")
                self.notify(db,row(db,'equipment',proposal['original_id'])['owner_id'],f"预约 #{booking['id']}：已改用其他装备")
                self.notify(db,equipment['owner_id'],f"预约 #{booking['id']} 已更换为你负责的装备")
            else:
                require(booking['risk'],'仅可为有交付风险的预约提议换装')
                db.execute("UPDATE replacements SET status='closed' WHERE reservation_id=? AND status IN ('pending','accepted')",(booking['id'],))
                key=db.execute('INSERT INTO replacements(reservation_id,original_id,equipment_id,created) VALUES(?,?,?,?)',
                               (booking['id'],booking['equipment_id'],equipment['id'],stamp())).lastrowid
                self.notify(db,booking['user_id'],f"预约 #{booking['id']} 有换装提议，请确认")
        self.audit(db,user,action,'reservations',booking['id'],f'换装提议 #{key}',request)
        return {'id':key,'message':'换装操作成功'}

    def handover_command(self, db, user, action, data, request):
        key=data.get('id')
        booking=row(db,'reservations',key)
        equipment=row(db,'equipment',booking['equipment_id'])
        current=now()
        if action=='cancel_reservation':
            require(booking['user_id']==user['id'] or (user['active'] and user['role']=='admin' and booking['risk']),'只能取消本人或有交付异常的预约','FORBIDDEN',403)
            if booking['status']=='cancelled':
                return {'id':key,'message':'已取消预约'}
            require(booking['status']=='reserved','已借出装备须归还')
            db.execute("UPDATE reservations SET status='cancelled' WHERE id=?",(key,))
            self.reservation_event(db,user,'cancel',request,key,
                                   None if booking['user_id']==user['id'] else '交付异常取消')
            self.notify(db,booking['user_id'],f'预约 #{key} 已取消')
        else:
            self.owner(user,equipment)
            if action=='borrow':
                if booking['borrowed']:
                    return {'id':key,'message':'已记录借出'}
                require(booking['status']=='reserved' and parse(booking['start'])<=current<pickup_deadline(booking),'不在可取用时段或预约已取消')
                require(equipment['status']=='active' and not equipment['locked'] and not booking['term_issue'],'装备状态或交接条件不允许借出','CONFLICT',409)
                require(service_at(json.loads(booking['terms']) if booking['terms'] else equipment_terms(equipment),current),'超出原约定服务时段','SERVICE_WINDOW',409)
                require(not db.execute("SELECT 1 FROM reservations WHERE equipment_id=? AND status IN ('borrowed','overdue')",(equipment['id'],)).fetchone(),'前次借用尚未归还验收','CONFLICT',409)
                require(str(data.get('note','')).strip(),'请记录实物及借用人核验说明')
                db.execute("UPDATE reservations SET status='borrowed',borrowed=?,note=? WHERE id=?",(stamp(current),data['note'],key))
                self.reservation_event(db,user,'borrow',request,key)
                self.notify(db,booking['user_id'],f'预约 #{key} 已借出')
            else:
                if action=='return' and booking['status']=='completed':
                    return {'id':key,'message':'已记录归还'}
                require(booking['status'] in ('borrowed','overdue') or (action=='receive_return' and booking['status']=='completed'),'仅已借出的装备可登记交回')
                received=parse(data['received']) if data.get('received') else parse(booking['received']) if booking['received'] else current
                require(received<=current and (not booking['borrowed'] or received>=parse(booking['borrowed'])) and (not booking['returned'] or received<=parse(booking['returned'])),'实际交回时间超出交接范围')
                if booking['received'] and stamp(received)!=booking['received']:
                    require(str(data.get('reason','')).strip() and str(data.get('evidence','')).strip(),'更正交回时间须提供理由和证据')
                if action=='receive_return' and booking['received']==stamp(received):
                    return {'id':key,'message':'已记录交回'}
                if action=='return':
                    require(data.get('condition') in ('good','damaged') and str(data.get('note','')).strip(),'请填写完好情况与验收说明')
                self.record_receipt(db,booking,received,current)
                if action=='receive_return' and booking['status']!='completed':
                    self.risk(db,equipment['id'],'前序装备已交回待验收，存在交付风险')
                if action=='return':
                    self.finish_inspection(db,user,booking,equipment,data,request)
        fields = ('status','borrowed','received','received_logged','returned','condition','note')
        updated = row(db,'reservations',key)
        self.audit_change(db,user,action,'reservations',key,{field:booking[field] for field in fields},
                          {field:updated[field] for field in fields},request,reason=data.get('reason'),evidence=data.get('evidence'))
        return {'id':key,'message':'交接操作成功'}

    def record_receipt(self, db, booking, received, current):
        key=booking['id']
        if stamp(received)!=booking['received']:
            db.execute("UPDATE reservations SET received=?,received_logged=?,status=CASE WHEN status='completed' THEN status ELSE 'borrowed' END WHERE id=?",
                       (stamp(received),stamp(current),key))
        if stamp(received)>booking['end']:
            self.violation(db,booking['user_id'],'overdue',key,booking['end'],'实际归还时间超过应还时间','effective')
            return
        violation=db.execute("SELECT * FROM violations WHERE kind='overdue' AND object_id=? AND status='effective'",(key,)).fetchone()
        if violation:
            self.revoke_violation(db,violation)
            for appeal in db.execute("SELECT id FROM appeals WHERE violation_id=? AND status='pending'",(violation['id'],)).fetchall():
                self.note_review_close(db,'appeals',appeal['id'])
            db.execute("UPDATE appeals SET status='closed',decision=? WHERE violation_id=? AND status='pending'",('按时交回，误记逾期已撤销',violation['id']))
            self.notify(db,booking['user_id'],f"违规 #{violation['id']} 已撤销：核实按时交回")

    def finish_inspection(self, db, user, booking, equipment, data, request):
        key=booking['id']
        db.execute("UPDATE reservations SET status='completed',returned=?,condition=?,note=? WHERE id=?",(stamp(),data['condition'],data['note'],key))
        if data['condition']=='damaged':
            if equipment['status']=='active':
                db.execute("UPDATE equipment SET status='maintenance' WHERE id=?",(equipment['id'],))
            self.risk(db,equipment['id'],'装备归还报损，等待维修')
            self.violation(db,booking['user_id'],'damage',key,stamp(),data['note'],'pending')
            self.save_evidence(db,user,'reservations',key,data.get('images'))
        self.reservation_event(db,user,'return',request,key)
        self.notify(db,booking['user_id'],f'预约 #{key} 已验收归还')
        self.clear_risk(db,equipment['id'])

    def command(self, user, action, data, request):
        if action=='retry_task':
            with self.database.read() as db:
                self.admin(row(db,'users',user['id']))
            success = self.run_scheduler()
            with self.database.transaction() as db:
                self.audit(db,user,action,'system',0,'时钟任务重试',request,result='success' if success else 'failure')
            return {'success':success}
        operation = data.get('operation_id')
        if operation is not None:
            require(isinstance(operation,str) and 1<=len(operation)<=100,'重试标识格式无效')
        signature_data = {key:value for key,value in data.items() if key not in ('operation_id','password','new_password')}
        signature = hashlib.sha256(json.dumps([action,signature_data],sort_keys=True).encode()).hexdigest()
        failure = None
        with self.database.transaction() as db:
            user = row(db,'users',user['id'])
            previous = db.execute('SELECT * FROM operations WHERE user_id=? AND token=?',(user['id'],operation)).fetchone() if operation else None
            if previous:
                legacy = json.dumps({k:v for k,v in data.items() if k!='operation_id'},sort_keys=True)
                require(previous['signature']==signature or (action=='reserve' and previous['signature']==legacy),'同一重试标识不可用于不同请求','CONFLICT',409)
                result = json.loads(previous['result'])
                if 'error' in result:
                    raise DomainError(*result['error'])
                return result
            operation_key = operation or request
            if action in ('register','reserve') and user['active']:
                # Recheck under the same write lock. The new restriction survives a rejected command.
                self.roll_restrictions(db,user['id'])
            if action=='reserve':
                self.reservation_event(db,user,'submit',request,0)
            db.execute('SAVEPOINT business')
            try:
                require(user['active'] or action in ('cancel_registration','request_cancellation','cancel_reservation','appeal','violation_detail','add_evidence','read_notification','read_other_notifications'), '账号已停用', 'FORBIDDEN', 403)
                result = self.execute_command(db,user,action,data,request)
            except DomainError as error:
                db.execute('ROLLBACK TO business')
                failure = error
                result = {'error':[error.code,error.message,error.status]}
                if action=='reserve' and error.status==409:
                    self.reservation_event(db,user,'conflict',request,0,error.code)
            db.execute('RELEASE business')
            db.execute('INSERT INTO operations(user_id,token,signature,result,request_id) VALUES(?,?,?,?,?)',
                       (user['id'],operation_key,signature,json.dumps(result,ensure_ascii=False),request))
        if failure:
            raise failure
        return result

    def execute_command(self, db, user, action, data, request):
        key = data.get('id')
        kind = action
        summary = action
        if action == 'save_activity':
            require(user['role']=='leader', '需要领队权限', 'FORBIDDEN', 403)
            fields = list(ACTIVITY_FIELDS)
            data = {**data,'deadline':data.get('deadline') or data.get('start')}
            for field in fields:
                require(data.get(field) is not None and str(data[field]).strip(),f'缺少活动字段：{field}')
            if 'sport_type' in data or not key:
                sport_type = data.get('sport_type')
                require(sport_type is None or sport_type == '' or sport_type in SPORT_TYPES, '请选择有效运动类型')
                data['sport_type'] = sport_type or None
                fields.append('sport_type')
            start, end, deadline = (parse(data[f]) for f in ('start','end','deadline'))
            require(now()<start<end and deadline<=start, '活动须在未来开始，结束晚于开始，截止不晚于开始')
            require(type(data['capacity']) is int and 0<data['capacity']<=2**63-1, '人数上限须为正整数')
            values = [stamp(parse(data[f])) if f in ('start','end','deadline') else data[f] for f in fields]
            if key:
                a = row(db, 'activities', key); self.owner(user, a)
                require(a['status']=='draft', '仅草稿可编辑；发布后请先下架或取消重建')
                db.execute('UPDATE activities SET '+','.join(f+'=?' for f in fields)+' WHERE id=?', (*values,key))
            else:
                a = None
                fields.extend(('owner_id','created'))
                key = db.execute('INSERT INTO activities('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')', (*values,user['id'],stamp())).lastrowid
            self.audit_change(db,user,action,'activities',key,{field:a[field] for field in fields} if a else None,
                              dict(zip(fields,values)),request)
            return {'id':key,'message':'操作成功'}
        elif action in ('submit_activity','review_activity','cancel_activity','unpublish_activity','change_capacity','review_capacity'):
            if action in ('change_capacity','review_capacity'):
                return self.capacity_command(db,user,action,data,request)
            a = row(db, 'activities', key); kind='activities'
            if action=='review_activity':
                self.admin(user); require(user['id'] not in (a['owner_id'],a['submitted_by']), '不能审核本人提交的活动')
                require(a['status']=='pending', '仅可审核待审核活动')
                approved = data.get('approve') is True
                require(str(data.get('reason','')).strip(), '审核须填写理由')
                require(parse(a['start'])>now(), '活动开始时间已过，请驳回后修改' ) if approved else None
                db.execute('UPDATE activities SET status=?,reason=?,first_published=COALESCE(first_published,?) WHERE id=?', ('published' if approved else 'draft',data.get('reason',''),stamp() if approved else None,key))
                self.notify(db,a['owner_id'],f'活动 #{key} 审核'+('通过' if approved else '驳回：'+data['reason']))
            else:
                self.owner(user,a) if user['role']!='admin' else self.admin(user)
                if action=='submit_activity':
                    self.owner(user,a)
                    require(a['status']=='draft' and parse(a['start'])>now(), '仅未来活动草稿可提交')
                    for field in ('route','difficulty','safety'):
                        require(isinstance(a[field],str) and a[field].strip(),f'缺少活动字段：{field}')
                    db.execute("UPDATE activities SET status='pending',submitted_by=? WHERE id=?",(user['id'],key))
                elif action=='unpublish_activity':
                    self.owner(user,a)
                    allowed = db.execute(f'SELECT 1 FROM activities a WHERE a.id=? AND {CAN_UNPUBLISH}',
                                         (key,user['id'],stamp())).fetchone()
                    require(allowed,'仅未开始且无报名历史的已发布活动可下架修改')
                    db.execute("UPDATE capacity_requests SET status='closed' WHERE activity_id=? AND status='pending'",(key,))
                    db.execute("UPDATE activities SET status='draft' WHERE id=?",(key,))
                else:
                    require(str(data.get('reason','')).strip(), '取消或中止须填写原因')
                    current = now()
                    require(a['status'] not in ('ended','cancelled') and current<parse(a['end']), '活动已结束或取消')
                    aborted = current>=parse(a['start'])
                    require(not aborted or a['status'] in ('published','running'),'只有进行中的活动可中止')
                    db.execute('UPDATE activities SET status=?,reason=?,aborted=? WHERE id=?',
                               ('ended' if aborted else 'cancelled',data['reason'],aborted,key))
                    db.execute("UPDATE capacity_requests SET status='closed' WHERE activity_id=? AND status='pending'",(key,))
                    for r in db.execute(f"SELECT * FROM registrations WHERE activity_id=? AND status IN {ACTIVE_REGISTRATIONS}",(key,)).fetchall():
                        if r['status']!='completed':
                            db.execute('UPDATE registrations SET status=? WHERE id=?',('interrupted' if aborted else 'cancelled',r['id']))
                        self.close_cancellations(db,r['id'],'活动已中止' if aborted else '活动已取消')
                        self.cancel_linked(db,r['id'],user,request)
                        self.notify(db,r['user_id'],f'活动 #{key} 已取消/中止：'+data['reason'])
            updated = row(db,'activities',key)
            values = ('status','aborted','first_published')
            self.audit_change(db,user,action,kind,key,{field:a[field] for field in values},
                              {field:updated[field] for field in values},request,reason=data.get('reason'))
            return {'id':key,'message':'操作成功'}
        elif action=='register':
            self.eligible(db,user); a=row(db,'activities',key); kind='registrations'
            existing=db.execute(f"SELECT id FROM registrations WHERE activity_id=? AND user_id=? AND status IN {ACTIVE_REGISTRATIONS}",(key,user['id'])).fetchone()
            if existing: return {'id':existing['id'],'message':'已报名'}
            require(a['status']=='published' and now()<parse(a['start']) and now()<parse(a['deadline'] or a['start']), '活动尚未发布或报名已截止')
            require(self.enrolled(db,key)<a['capacity'], '活动已满员', 'CONFLICT',409)
            for old in db.execute("SELECT id FROM registrations WHERE activity_id=? AND user_id=? AND status='cancelled'",(key,user['id'])).fetchall():
                self.close_cancellations(db,old['id'],'用户已重新报名')
            key=db.execute('INSERT INTO registrations(user_id,activity_id,created) VALUES(?,?,?)',(user['id'],key,stamp())).lastrowid
        elif action in ('request_cancellation','review_cancellation'):
            return self.cancellation_command(db,user,action,data,request)
        elif action in ('cancel_registration','checkin','complete_registration','report_absence'):
            r=row(db,'registrations',key); a=row(db,'activities',r['activity_id']); kind='registrations'
            if action=='cancel_registration':
                require(r['user_id']==user['id'],'只能取消本人报名','FORBIDDEN',403)
                if r['status']=='cancelled':
                    return {'id':key,'message':'已取消报名'}
                require(parse(a['start'])-now()>=timedelta(hours=24), '不足24小时，请向管理员申请例外取消','EXCEPTION_REQUIRED',409)
                require(r['status']=='registered' and a['status']=='published', '当前状态不能取消')
                self.cancel_registration(db,r,user,request,data.get('reason') or '用户取消')
            else:
                self.owner(user,a)
                require(r['status'] not in ('cancelled','interrupted') and not a['aborted'], '已取消或中止的报名不可操作')
                if action=='checkin':
                    current = now()
                    require(parse(a['start'])<=current, '活动开始后才可签到')
                    reason = str(data.get('reason','')).strip()
                    require(reason,'签到或更正须填写说明')
                    require(a['status'] in ('published','running','ended'), '活动当前不可签到')
                    require(r['status'] in ('registered','checked_in'), '当前状态不可签到')
                    require(not db.execute("SELECT 1 FROM violations WHERE kind='absence' AND object_id=? AND status!='revoked'",(key,)).fetchone(), '请先处理缺席核定记录再更正签到')
                    target=data.get('status','checked_in')
                    require(target in ('registered','checked_in'),'签到目标状态无效')
                    checkin=stamp(parse(data['checkin'])) if data.get('checkin') else r['checkin'] or stamp(current)
                    if target=='checked_in':
                        require(parse(a['start'])<=parse(checkin)<parse(a['end']) and parse(checkin)<=current,'签到时间须在活动进行期间')
                    correcting = r['status']=='checked_in' or current>=parse(a['end']) or target=='registered'
                    # Existing clients supply the evidence in the operation explanation.
                    evidence = str(data.get('evidence') or reason).strip() if correcting else None
                    recorded = checkin if target=='checked_in' else None
                    db.execute('UPDATE registrations SET status=?,checkin=? WHERE id=?',(target,recorded,key))
                    self.audit_change(db,user,action,kind,key,{'status':r['status'],'checkin':r['checkin']},
                                      {'status':target,'checkin':recorded},request,reason=reason,evidence=evidence)
                    return {'id':key,'message':'操作成功'}
                else:
                    require(a['status'] in ('published','running','ended') and now()>=parse(a['end']), '活动结束后才可确认结果')
                    if action=='complete_registration':
                        require(r['status'] in ('checked_in','completed'), '仅签到者可确认完成')
                        db.execute("UPDATE registrations SET status='completed' WHERE id=?",(key,))
                        self.audit_change(db,user,action,kind,key,{'status':r['status']},{'status':'completed'},request)
                        return {'id':key,'message':'操作成功'}
                    else:
                        require(r['status']=='registered' and data.get('evidence'), '须提供未签到者的缺席证据')
                        self.violation(db,r['user_id'],'absence',key,a['end'],data['evidence'],'pending')
        elif action in ('save_equipment','submit_equipment','review_equipment','equipment_state','lock_equipment','flag_equipment_terms'):
            return self.equipment_command(db,user,action,data,request)
        elif action in ('propose_replacement','accept_replacement','apply_replacement'):
            return self.replacement_command(db,user,action,data,request)
        elif action=='set_independent_limit':
            self.admin(user)
            hours = data.get('hours')
            require(type(hours) is int and hours>0,'借期上限须为正整数小时')
            db.execute("INSERT OR REPLACE INTO settings VALUES('independent_limit',?)",(str(hours),))
        elif action=='reserve':
            self.eligible(db,user)
            start,end=parse(data.get('start')),parse(data.get('end'))
            current=now()
            require(current.replace(microsecond=0)<=start and stamp(start)<stamp(end), '取用时间须在未来且早于归还时间')
            ids=data.get('equipment_ids')
            require(isinstance(ids,list) and ids and all(type(item) is int for item in ids) and len(set(ids))==len(ids),'请选择不重复的装备实例')
            registration=data.get('registration_id')
            if registration:
                r=row(db,'registrations',registration)
                a=row(db,'activities',r['activity_id'])
                require(r['user_id']==user['id'] and r['status'] in ('registered','checked_in') and a['status'] in ('published','running'), '关联报名无效或不属于本人')
                require(start<=parse(a['start']) and end>=parse(a['end']), '预约区间须覆盖整个活动','ACTIVITY_COVERAGE',409)
            else:
                require((end-start).total_seconds()<=3600*self.independent_limit(db),'超过独立预约最长借期','LOAN_LIMIT',409)
            bookings=[]
            conflicts=[]
            for eid in ids:
                try:
                    equipment = row(db,'equipment',eid)
                    terms = self.validate_booking(db,equipment,start,end,current)
                    bookings.append((eid,terms))
                except DomainError as error:
                    conflicts.append((eid,error))
            if conflicts:
                if len(ids)==1:
                    raise conflicts[0][1]
                reasons={eid:error.message for eid,error in conflicts}
                detail='；'.join(f'装备 #{eid}：'+reasons.get(eid,'校验通过，整批未提交') for eid in ids)
                raise DomainError('BATCH_CONFLICT',detail,409)
            keys=[]
            batch=secrets.token_urlsafe(16)
            for eid,terms in bookings:
                rid=db.execute('INSERT INTO reservations(user_id,equipment_id,registration_id,start,end,created,terms,batch) VALUES(?,?,?,?,?,?,?,?)',
                               (user['id'],eid,registration,stamp(start),stamp(end),stamp(),terms,batch)).lastrowid
                keys.append(rid)
                self.audit(db,user,action,'reservations',rid,'创建预约',request)
                self.reservation_event(db,user,'success',request,rid)
            return {'ids':keys,'batch':batch,'message':'全部预约成功'}
        elif action in ('cancel_reservation','borrow','receive_return','return'):
            return self.handover_command(db,user,action,data,request)
        elif action=='review_violation':
            self.admin(user)
            v=row(db,'violations',key)
            require(user['id']!=v['user_id'],'不能核定涉及本人的违规','FORBIDDEN',403)
            require(v['status']=='pending' and str(data.get('reason','')).strip(),'仅可核定待处理违规，须填写理由')
            approved=data.get('approve') is True
            if approved and v['kind']=='absence':
                registration=row(db,'registrations',v['object_id'])
                activity=row(db,'activities',registration['activity_id'])
                require(registration['status']=='registered' and not activity['aborted'] and now()>=parse(activity['end']),
                        '只有正常结束活动的有效未签到报名可核定缺席')
                require(not db.execute("SELECT 1 FROM cancellation_requests WHERE registration_id=? AND status='pending'",(registration['id'],)).fetchone(),'须先处理待审例外取消','CONFLICT',409)
            state='effective' if approved else 'revoked'
            db.execute('UPDATE violations SET status=?,notified=? WHERE id=?',(state,stamp(),key))
            if approved:
                self.restrict(db,v['user_id'])
            self.notify(db,v['user_id'],f'违规 #{key} 核定为 {state}：'+data['reason'])
            self.audit_change(db,user,action,'violations',key,{'status':v['status']},{'status':state},request,reason=data['reason'])
            return {'id':key,'message':'操作成功'}
        elif action=='violation_detail':
            v=row(db,'violations',key)
            require(v['user_id']==user['id'],'只能查看本人违规详情','FORBIDDEN',403)
            if v['status']=='effective' and not v['read_at']:
                v['read_at']=stamp()
                db.execute('UPDATE violations SET read_at=? WHERE id=?',(v['read_at'],key))
            limits=[dict(item) for item in db.execute('SELECT * FROM restrictions WHERE user_id=? ORDER BY id DESC',(user['id'],)) if key in json.loads(item['basis'])]
            deadline=stamp(parse(v['read_at'])+timedelta(days=7)) if v['read_at'] else None
            return {'violation':v,'appeal_deadline':deadline,'restrictions':limits}
        elif action=='appeal':
            v=row(db,'violations',key)
            require(v['user_id']==user['id'],'只能申诉本人违规','FORBIDDEN',403)
            require(v['status']=='effective' and v['read_at'] and now()<=parse(v['read_at'])+timedelta(days=7) and str(data.get('reason','')).strip(),'请阅读违规详情，并在首次阅读后7天内填写申诉理由')
            require(not db.execute("SELECT 1 FROM appeals WHERE violation_id=? AND status='pending'",(key,)).fetchone(),'已有待处理申诉','CONFLICT',409)
            key=db.execute('INSERT INTO appeals(violation_id,user_id,reason,created) VALUES(?,?,?,?)',(key,user['id'],data['reason'],stamp())).lastrowid
            self.save_evidence(db,user,'appeals',key,data.get('images'))
            kind='appeals'
        elif action=='review_appeal':
            self.admin(user,data)
            a=row(db,'appeals',key)
            require(user['id']!=a['user_id'],'不能裁定本人提交的申诉','FORBIDDEN',403)
            require(a['status']=='pending' and str(data.get('reason','')).strip(),'须填写待处理申诉的裁定理由')
            supported=data.get('approve') is True
            decision = 'supported' if supported else 'rejected'
            db.execute('UPDATE appeals SET status=?,decision=? WHERE id=?',(decision,data['reason'],key))
            self.note_review_close(db,'appeals',key)
            if supported:
                self.revoke_violation(db,row(db,'violations',a['violation_id']))
            self.notify(db,a['user_id'],f'申诉 #{key} '+('已支持' if supported else '已驳回')+'：'+data['reason'])
            self.audit_change(db,user,action,'appeals',key,{'status':a['status']},{'status':decision},request,reason=data['reason'])
            return {'id':key,'message':'操作成功'}
        elif action=='classify_violation':
            self.admin(user)
            v=row(db,'violations',key)
            severity=data.get('severity')
            require(severity in ('minor','major') and (not v['severity'] or str(data.get('reason','')).strip()),'请选择严重程度，更改分类须填写理由')
            db.execute('UPDATE violations SET severity=? WHERE id=?',(severity,key))
            self.audit_change(db,user,action,'violations',key,{'severity':v['severity']},{'severity':severity},
                              request,reason=data.get('reason'))
            return {'id':key,'message':'操作成功'}
        elif action=='report_damage':
            booking = row(db,'reservations',key)
            equipment = row(db,'equipment',booking['equipment_id'])
            require(booking['user_id']==user['id'] or (user['role']=='leader' and equipment['owner_id']==user['id']),'只能报告有关联的装备损坏','FORBIDDEN',403)
            require(booking['status'] in ('borrowed','overdue','completed') and str(data.get('reason','')).strip(),'报损须提供已借出预约和具体说明')
            self.save_evidence(db,user,'reservations',key,data.get('images'))
            if equipment['status']=='active':
                db.execute("UPDATE equipment SET status='maintenance' WHERE id=?",(equipment['id'],))
            self.risk(db,equipment['id'],'装备已报损，等待检查')
            self.reservation_event(db,user,'report_damage',request,key,data['reason'])
            self.notify(db,equipment['owner_id'],f'预约 #{key}：装备已报损，请核查')
            kind='reservations'
            summary='提交报损'
        elif action=='add_evidence':
            kind = data.get('type')
            require(kind in ('appeals','cancellation_requests','reservations'),'证据类型无效')
            owner,leader = self.evidence_permissions(db,kind,key)
            require(user['id']==owner or (user['active'] and user['id']==leader),'不能为此业务补充证据','FORBIDDEN',403)
            if kind!='reservations':
                require(row(db,kind,key)['status']=='pending','只能为待处理申请补充证据')
            else:
                require(row(db,kind,key)['status'] in ('borrowed','overdue','completed'),'只能为已借出的预约补充证据')
            reason = str(data.get('reason','')).strip()
            require(reason or data.get('images'),'请输入补充说明或上传图片')
            self.save_evidence(db,user,kind,key,data.get('images'))
            summary='补充证据'
        elif action=='reminder_preference':
            enabled = data.get('enabled')
            require(type(enabled) is bool,'无效的提醒设置')
            setting = (f"mute_reminders:{user['id']}",)
            if enabled:
                db.execute('DELETE FROM settings WHERE key=?',setting)
            else:
                db.execute("INSERT OR IGNORE INTO settings VALUES(?,'1')",setting)
        elif action=='record_course_review':
            self.admin(user,data)
            closed = parse(data.get('closed'))
            require(closed<=now(),'复查结束时刻不能在未来')
            db.execute("INSERT OR REPLACE INTO settings VALUES('course_review_closed',?)",(stamp(closed),))
            summary=stamp(closed)
        elif action=='cleanup_evidence':
            self.admin(user,data)
            return self.cleanup_evidence(db,user,request)
        elif action=='retry_notification':
            self.admin(user)
            notification = row(db,'notification_outbox',key)
            if not notification['delivered']:
                self.deliver_next(db,notification)
            kind='notification_outbox'
        elif action=='manage_user':
            self.admin(user,data); target=row(db,'users',key)
            require(target['id']!=user['id'] and target['role']!='admin','不可修改自己或其他管理员')
            role=data.get('role',target['role']); active=data.get('active',target['active'])
            require(role in ('user','leader') and active in (0,1),'角色或状态无效')
            if target['role']=='leader' and (role!='leader' or not active):
                require(not db.execute("SELECT 1 FROM activities WHERE owner_id=? AND status NOT IN ('ended','cancelled') UNION ALL SELECT 1 FROM equipment WHERE owner_id=?",(key,key)).fetchone(),'领队尚有活动或装备责任，须先移交')
            db.execute('UPDATE users SET role=?,active=? WHERE id=?',(role,active,key))
            self.notify(db,key,'管理员更新了你的角色或账号状态')
            summary=json.dumps({'before':{'role':target['role'],'active':target['active']},'after':{'role':role,'active':active}})
            kind='users'
        elif action=='create_admin':
            self.admin(user,data)
            account = str(data.get('account','')).strip().lower()
            name = str(data.get('name','')).strip()
            require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',account) and 1<=len(name)<=40,'请填写管理员邮箱和姓名')
            require(not db.execute('SELECT 1 FROM users WHERE account=? UNION SELECT 1 FROM verified_contacts WHERE account=?',(account,account)).fetchone(),'账号已存在','CONFLICT',409)
            key = db.execute("INSERT INTO users(account,name,password,role,created) VALUES(?,?,?,'admin',?)",
                             (account,name,password_hash(data.get('new_password')),stamp())).lastrowid
            kind='users'
        elif action in ('transfer','confirm_transfer','approve_transfer'):
            return self.transfer_command(db,user,action,data,request)
        elif action=='read_notification':
            n=row(db,'notifications',key); require(n['user_id']==user['id'],'无权限','FORBIDDEN',403)
            db.execute('UPDATE notifications SET read=1 WHERE id=?',(key,))
        elif action=='read_other_notifications':
            uid = user['id']
            through = db.execute('SELECT COALESCE(MAX(id),0) FROM notifications WHERE user_id=?',(uid,)).fetchone()[0]
            important_keys = ','.join('?' for _ in IMPORTANT_NOTIFICATIONS)
            updated = db.execute(f"UPDATE notifications SET read=1 WHERE user_id=? AND read=0 AND COALESCE(message_key,'') NOT IN ({important_keys})",
                                 (uid,*IMPORTANT_NOTIFICATIONS)).rowcount
            self.audit(db,user,action,'notifications',None,json.dumps({'marked_read':updated}),request)
            return {'through_id':through,'marked_read':updated}
        else:
            raise DomainError('NOT_FOUND','未知操作',404)
        self.audit(db,user,action,kind,key,summary+(': '+str(data.get('reason','')) if data.get('reason') else ''),request)
        return {'id':key,'message':'操作成功'}


    def audits(self, user, filters):
        clauses=[]; values=[]
        for param,column in [('actor_id','actor_id'),('type','object_type'),('id','object_id')]:
            if filters.get(param): clauses.append(column+'=?'); values.append(filters[param])
        for param,operator in [('start','>='),('end','<')]:
            if filters.get(param): clauses.append('created'+operator+'?'); values.append(stamp(parse(filters[param])))
        offset=int(filters.get('offset',0));require(offset>=0,'分页位置无效')
        with self.database.read() as db:
            self.admin(row(db,'users',user['id']))
            return [dict(r) for r in db.execute('SELECT * FROM audit'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY id DESC LIMIT 100 OFFSET ?',(*values,offset))]

    def statistics(self, user, start, end):
        with self.database.read() as db:
            self.admin(row(db,'users',user['id']))
            start,end=stamp(parse(start)),stamp(parse(end)); require(start<end,'统计区间无效')
            definitions={'首次发布活动':('activities','first_published',''), '成功报名人次':('registrations','created',''), '其中已取消报名':('registrations','created'," AND status='cancelled'"), '完成借还':('reservations','returned'," AND status='completed'"), '有效违规':('violations','event_time'," AND status='effective'"), '新增用户':('users','created','')}
            return {name:db.execute(f'SELECT COUNT(*) FROM {table} WHERE {field}>=? AND {field}<?'+extra,(start,end)).fetchone()[0] for name,(table,field,extra) in definitions.items()}
