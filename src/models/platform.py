"""Domain model: permissions, state machines and atomic scheduling rules.

This module knows nothing about HTTP or HTML. All time values are normalized UTC.
"""
import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
from datetime import datetime, timedelta, timezone
from models.messages import payload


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
    def __init__(self, database):
        self.database = database
        # Bound Python/SQLite row conversion contention under many reader threads.
        self.snapshot_lock=threading.Lock()

    def audit(self, db, user, action, kind, key, summary, request):
        db.execute('INSERT INTO audit(actor_id,role,created,action,object_type,object_id,request_id,summary,result) VALUES(?,?,?,?,?,?,?,?,?)',
                   (user['id'], user['role'], stamp(), action, kind, key, request, summary, 'success'))

    def notify(self, db, user_id, message):
        # Queue transactionally; delivery failures must never undo business state.
        key,params=payload(message)
        db.execute('INSERT INTO notification_outbox(user_id,message,created,message_key,message_params) VALUES(?,?,?,?,?)', (user_id, message, stamp(),key,json.dumps(params,ensure_ascii=False)))

    def deliver_notifications(self):
        with self.database.transaction() as db:
            for n in db.execute('SELECT * FROM notification_outbox WHERE delivered=0').fetchall():
                self.deliver_notification(db, n)
                db.execute('UPDATE notification_outbox SET delivered=1 WHERE id=?', (n['id'],))

    def deliver_notification(self, db, notification):
        key,params=payload(notification['message'])
        db.execute('INSERT OR IGNORE INTO notifications(user_id,message,created,outbox_id,message_key,message_params) VALUES(?,?,?,?,?,?)',
                   (notification['user_id'],notification['message'],notification['created'],notification['id'],notification['message_key'] or key,notification['message_params'] or json.dumps(params,ensure_ascii=False)))

    def eligible(self, db, user):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        blocked = db.execute('SELECT 1 FROM restrictions WHERE user_id=? AND revoked=0 AND start<=? AND end>?', (user['id'], stamp(), stamp())).fetchone()
        require(not blocked, '信用受限期间不能新增报名、预约或取用；仍可归还及申诉', 'RESTRICTED', 403)

    def owner(self, user, item):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        require(user['role'] == 'leader' and item['owner_id'] == user['id'], '仅负责此记录的领队可操作', 'FORBIDDEN', 403)

    def admin(self, user, data=None):
        require(user['active'], '账号已停用', 'FORBIDDEN', 403)
        require(user['role'] == 'admin', '需要管理员权限', 'FORBIDDEN', 403)
        if data is not None:
            require(password_ok(data.get('password', ''), user['password']), '请重新验证管理员密码', 'FORBIDDEN', 403)

    def authenticate(self, token):
        with self.database.read() as db:
            result = db.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>?', (token, stamp())).fetchone()
            require(result, '请先登录', 'UNAUTHENTICATED', 401)
            return dict(result)

    def signup(self, data):
        account = str(data.get('account', '')).strip().lower()
        require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+|1[3-9]\d{9}', account), '请输入邮箱或中国大陆手机号')
        name = str(data.get('name', '')).strip()
        require(1 <= len(name) <= 40, '请输入姓名（最多40字）')
        hashed = password_hash(data.get('password'))
        with self.database.transaction() as db:
            require(not db.execute('SELECT 1 FROM users WHERE account=?', (account,)).fetchone(), '账号已存在', 'CONFLICT', 409)
            db.execute('INSERT INTO users(account,name,password,created) VALUES(?,?,?,?)', (account, name, hashed, stamp()))
        return {'message': '注册成功，请登录'}

    def login(self, data):
        with self.database.transaction() as db:
            user = db.execute('SELECT * FROM users WHERE account=?', (str(data.get('account', '')).strip().lower(),)).fetchone()
            require(user and password_ok(data.get('password', ''), user['password']), '账号或密码错误', 'UNAUTHENTICATED', 401)
            token = secrets.token_urlsafe(32)
            db.execute('INSERT INTO sessions VALUES(?,?,?)', (token, user['id'], stamp(now() + timedelta(hours=12))))
            return {'token': token, 'name': user['name']}

    def reset_request(self, data, demo):
        require(demo, '当前未配置邮件通道，请联系管理员', 'UNAVAILABLE', 503)
        with self.database.transaction() as db:
            user = db.execute('SELECT id FROM users WHERE account=?', (str(data.get('account', '')).strip().lower(),)).fetchone()
            result = {'message': '教学通道：有效账号将返回一次性重置令牌'}
            if user:
                token = secrets.token_urlsafe(32)
                db.execute('DELETE FROM resets WHERE user_id=?', (user['id'],))
                db.execute('INSERT INTO resets VALUES(?,?,?)', (token, user['id'], stamp(now()+timedelta(minutes=10))))
                result['reset_token'] = token
            return result

    def reset(self, data):
        hashed = password_hash(data.get('password'))
        with self.database.transaction() as db:
            reset = db.execute('SELECT * FROM resets WHERE token=? AND expires>?', (data.get('token'), stamp())).fetchone()
            require(reset, '重置令牌无效或已过期')
            db.execute('UPDATE users SET password=? WHERE id=?', (hashed, reset['user_id']))
            db.execute('DELETE FROM sessions WHERE user_id=?', (reset['user_id'],))
            db.execute('DELETE FROM resets WHERE user_id=?', (reset['user_id'],))
        return {'message': '密码已重置，所有旧会话已失效'}

    def tick(self):
        with self.database.transaction() as db:
            t = stamp()
            before=db.total_changes
            system={'id':0,'role':'system'}
            request='scheduler-'+secrets.token_hex(8)
            for a in db.execute("SELECT id,status FROM activities WHERE (status='published' AND start<=?) OR (status='running' AND end<=?)",(t,t)).fetchall():
                final='ended' if db.execute('SELECT end FROM activities WHERE id=?',(a['id'],)).fetchone()[0]<=t else 'running'
                self.audit(db,system,'activity_clock','activities',a['id'],json.dumps({'before':a['status'],'after':final}),request)
            db.execute("UPDATE activities SET status='running' WHERE status='published' AND start<=?", (t,))
            db.execute("UPDATE activities SET status='ended' WHERE status='running' AND end<=?", (t,))
            for r in db.execute("SELECT * FROM reservations WHERE status='reserved'").fetchall():
                if now() >= min(parse(r['start'])+timedelta(hours=2), parse(r['end'])):
                    db.execute("UPDATE reservations SET status='cancelled',note='取用超时自动取消' WHERE id=?", (r['id'],))
                    self.notify(db, r['user_id'], f"预约 #{r['id']} 取用超时已取消")
                    self.audit(db,system,'pickup_timeout','reservations',r['id'],'reserved → cancelled',request)
            for r in db.execute("SELECT * FROM reservations WHERE status IN ('borrowed','overdue') AND end<?", (t,)).fetchall():
                if r['status']!='overdue':
                    db.execute("UPDATE reservations SET status='overdue' WHERE id=?", (r['id'],))
                    self.audit(db,system,'loan_overdue','reservations',r['id'],'borrowed → overdue',request)
                self.violation(db, r['user_id'], 'overdue', r['id'], r['end'], '超过应还时间仍未归还', 'effective')
                self.risk(db, r['equipment_id'], '前序借用逾期，存在交付风险')
            if db.total_changes>before:
                self.audit(db,{'id':0,'role':'system'},'scheduler_tick','system',0,'时钟推进、超时取消与逾期核定','scheduler-'+secrets.token_hex(8))
        try:
            self.deliver_notifications()
        except Exception:
            logging.exception('Notification delivery failed; queued messages will retry')

    def risk(self, db, equipment_id, message):
        for r in db.execute("SELECT * FROM reservations WHERE equipment_id=? AND status='reserved'", (equipment_id,)).fetchall():
            if r['risk'] != message:
                db.execute('UPDATE reservations SET risk=? WHERE id=?', (message, r['id']))
                self.notify(db, r['user_id'], f"预约 #{r['id']}：{message}")
                self.notify(db, row(db, 'equipment', equipment_id)['owner_id'], f"预约 #{r['id']}：{message}")

    def clear_risk(self, db, equipment_id):
        equipment=row(db,'equipment',equipment_id)
        blocked=db.execute("SELECT 1 FROM reservations WHERE equipment_id=? AND (status='overdue' OR (status='borrowed' AND end<?))",(equipment_id,stamp())).fetchone()
        if equipment['status']=='active' and not blocked:
            for r in db.execute("SELECT id,user_id FROM reservations WHERE equipment_id=? AND status='reserved' AND COALESCE(risk,'')!=''",(equipment_id,)).fetchall():
                db.execute('UPDATE reservations SET risk=NULL WHERE id=?',(r['id'],))
                self.notify(db,r['user_id'],f"预约 #{r['id']}：交付风险已解除")

    def failed_operation(self, user, action, code, request):
        # Only fixed error codes and route names are retained, never submitted secrets.
        with self.database.transaction() as db:
            db.execute('INSERT INTO audit(actor_id,role,created,action,object_type,request_id,summary,result) VALUES(?,?,?,?,?,?,?,?)',
                       (user['id'] if user else None,user['role'] if user else 'anonymous',stamp(),action[:100],'request',request,code,'failure'))

    def violation(self, db, user_id, kind, object_id, event, evidence, status):
        exists = db.execute('SELECT id FROM violations WHERE kind=? AND object_id=?', (kind, object_id)).fetchone()
        if exists:
            return exists['id']
        key = db.execute('INSERT INTO violations(user_id,kind,object_id,event_time,evidence,status,notified) VALUES(?,?,?,?,?,?,?)', (user_id, kind, object_id, event, evidence, status, stamp())).lastrowid
        self.notify(db, user_id, f'违规记录 #{key}：{kind}，状态 {status}，可在7天内申诉')
        if status == 'effective':
            self.restrict(db, user_id)
        return key

    def restrict(self, db, user_id):
        if db.execute('SELECT 1 FROM restrictions WHERE user_id=? AND revoked=0 AND end>?', (user_id, stamp())).fetchone():
            return
        records = db.execute("SELECT id FROM violations WHERE user_id=? AND status='effective' AND used=0 AND event_time>=? AND event_time<=? ORDER BY event_time", (user_id, stamp(now()-timedelta(days=30)), stamp())).fetchall()
        if len(records) >= 3:
            ids = [v['id'] for v in records]
            db.execute('INSERT INTO restrictions(user_id,start,end,basis) VALUES(?,?,?,?)', (user_id, stamp(), stamp(now()+timedelta(days=30)), json.dumps(ids)))
            db.executemany('UPDATE violations SET used=1 WHERE id=?', [(i,) for i in ids])
            self.notify(db, user_id, '30天内有效违规达到3次，暂停新增业务30天')

    def cancel_linked(self, db, registration_id):
        for r in db.execute("SELECT * FROM reservations WHERE registration_id=? AND status IN ('reserved','borrowed','overdue')", (registration_id,)).fetchall():
            if r['status'] == 'reserved':
                db.execute("UPDATE reservations SET status='cancelled',note='关联报名取消' WHERE id=?", (r['id'],))
            message = f"关联报名取消：预约 #{r['id']} " + ('已取消' if r['status'] == 'reserved' else '已借出，请继续履行归还义务')
            self.notify(db, r['user_id'], message)
            self.notify(db, row(db, 'equipment', r['equipment_id'])['owner_id'], message)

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
            activity_clause="a.status NOT IN ('draft','pending') OR a.owner_id=? OR ?"
            activity_params=(manager,admin)
            activity_total=db.execute('SELECT COUNT(*) FROM activities a WHERE '+activity_clause,activity_params).fetchone()[0]
            activities = [dict(x) for x in db.execute("SELECT a.*,u.name AS owner_name,(SELECT COUNT(*) FROM registrations r WHERE r.activity_id=a.id AND r.status!='cancelled') AS enrolled FROM activities a JOIN users u ON u.id=a.owner_id WHERE "+activity_clause+' ORDER BY a.id LIMIT ? OFFSET ?',(*activity_params,page_limit,offsets['activities']))]
            equipment_clause='e.status!=? OR e.owner_id=? OR ?';equipment_params=('pending',manager,admin)
            equipment_total=db.execute('SELECT COUNT(*) FROM equipment e WHERE '+equipment_clause,equipment_params).fetchone()[0]
            equipment = [dict(x) for x in db.execute('SELECT e.*,u.name AS owner_name FROM equipment e JOIN users u ON u.id=e.owner_id WHERE '+equipment_clause+' ORDER BY e.id LIMIT ? OFFSET ?',(*equipment_params,page_limit,offsets['equipment']))]
            registration_clause='r.user_id=? OR a.owner_id=? OR ?';registration_params=(uid,manager,admin)
            registration_total=db.execute('SELECT COUNT(*) FROM registrations r JOIN activities a ON a.id=r.activity_id WHERE '+registration_clause,registration_params).fetchone()[0]
            registrations = [dict(x) for x in db.execute('SELECT r.*,u.name AS user_name,a.title FROM registrations r JOIN users u ON u.id=r.user_id JOIN activities a ON a.id=r.activity_id WHERE '+registration_clause+' ORDER BY r.id DESC LIMIT ? OFFSET ?',(*registration_params,page_limit,offsets['registrations']))]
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
            result = {'user': {k:user[k] for k in ('id','name','account','role','active')}, 'activities': activities, 'equipment': equipment, 'registrations': registrations, 'reservations': reservations}
            result['momentum']={
                'open_activities':db.execute("SELECT COUNT(*) FROM activities WHERE status='published' AND start>?",(stamp(),)).fetchone()[0],
                'active_equipment':db.execute("SELECT COUNT(*) FROM equipment WHERE status='active'").fetchone()[0],
                'active_registrations':db.execute("SELECT COUNT(*) FROM registrations WHERE user_id=? AND status IN ('registered','checked_in')",(uid,)).fetchone()[0],
                'pickup_reservations':db.execute("SELECT COUNT(*) FROM reservations WHERE user_id=? AND status='reserved'",(uid,)).fetchone()[0]
            }
            result_totals={'activities':activity_total,'equipment':equipment_total,'registrations':registration_total,'reservations':reservation_total}
            for table in ('violations','appeals','notifications','restrictions'):
                where='' if admin and table!='notifications' else ' WHERE user_id=?'
                params=() if not where else (uid,)
                result_totals[table]=db.execute(f'SELECT COUNT(*) FROM {table}'+where,params).fetchone()[0]
                result[table] = [dict(x) for x in db.execute(f'SELECT * FROM {table}'+where+' ORDER BY id DESC LIMIT ? OFFSET ?',(*params,page_limit,offsets[table]))]
            if admin:
                result_totals['users']=db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
                result['users'] = [dict(x) for x in db.execute('SELECT id,name,role,active,created FROM users ORDER BY id DESC LIMIT ? OFFSET ?',(page_limit,offsets['users']))]
            pagination={}
            for name,records in list(result.items()):
                if not isinstance(records,list):continue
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
            require(activity['status'] not in ('draft','pending') or (user['active'] and (user['role']=='admin' or activity['owner_id']==user['id'])),'无权限','FORBIDDEN',403)
            activity['owner_name']=row(db,'users',activity['owner_id'])['name']
            activity['enrolled']=db.execute("SELECT COUNT(*) FROM registrations WHERE activity_id=? AND status!='cancelled'",(activity_id,)).fetchone()[0]
            return activity

    def initialize_admin(self, account, name, password):
        account=account.strip().lower()
        require(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',account),'管理员账号须为邮箱')
        require(1<=len(name.strip())<=40,'请输入姓名（最多40字）')
        hashed=password_hash(password)
        with self.database.transaction() as db:
            require(not db.execute("SELECT 1 FROM users WHERE role='admin'").fetchone(),'管理员已初始化','CONFLICT',409)
            key=db.execute("INSERT INTO users(account,name,password,role,created) VALUES(?,?,?,'admin',?)",(account,name.strip(),hashed,stamp())).lastrowid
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
                require(record['status']!='cancelled' and activity['status'] in ('published','running'),'仅可联系当前负责活动的有效报名者')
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
            return [dict(r) for r in db.execute("SELECT e.* FROM equipment e WHERE e.status='active' AND (?='' OR e.type=?) AND e.available_from<=? AND e.available_to>=? AND NOT EXISTS (SELECT 1 FROM reservations r WHERE r.equipment_id=e.id AND (r.status='overdue' OR (r.status='borrowed' AND r.end<?) OR (r.status IN ('reserved','borrowed') AND r.start<? AND r.end>?))) ORDER BY e.id",(filters.get('type',''),filters.get('type',''),stamp(start),stamp(end),stamp(),stamp(end),stamp(start)))]

    def command(self, user, action, data, request):
        with self.database.transaction() as db:
            user = row(db, 'users', user['id'])
            # Disabled users retain read, return and appeal access.
            require(user['active'] or action in ('return','appeal','read_notification'), '账号已停用', 'FORBIDDEN', 403)
            key = data.get('id')
            kind = action
            summary = action
            if action == 'save_activity':
                require(user['role']=='leader', '需要领队权限', 'FORBIDDEN', 403)
                fields = ['title','description','route','place','start','end','deadline','difficulty','capacity','safety']
                require(all(str(data.get(f, '')).strip() for f in fields), '请填写完整活动信息')
                start, end, deadline = (parse(data[f]) for f in ('start','end','deadline'))
                require(now()<start<end and deadline<=start, '活动须在未来开始，结束晚于开始，截止不晚于开始')
                require(isinstance(data['capacity'], int) and 1<=data['capacity']<=10000, '人数上限须为1–10000')
                values = [stamp(parse(data[f])) if f in ('start','end','deadline') else data[f] for f in fields]
                if key:
                    a = row(db, 'activities', key); self.owner(user, a)
                    require(a['status']=='draft', '仅草稿可编辑；发布后请先下架或取消重建')
                    db.execute('UPDATE activities SET '+','.join(f+'=?' for f in fields)+' WHERE id=?', (*values,key))
                else:
                    key = db.execute('INSERT INTO activities('+','.join(fields)+',owner_id,created) VALUES('+','.join('?' for _ in range(12))+')', (*values,user['id'],stamp())).lastrowid
            elif action in ('submit_activity','review_activity','cancel_activity','unpublish_activity'):
                a = row(db, 'activities', key); kind='activities'
                if action=='review_activity':
                    self.admin(user); require(a['owner_id']!=user['id'], '不能审核本人活动')
                    require(a['status']=='pending', '仅可审核待审核活动')
                    approved = data.get('approve') is True
                    require(approved or data.get('reason'), '驳回须填写理由')
                    require(parse(a['start'])>now(), '活动开始时间已过，请驳回后修改' ) if approved else None
                    db.execute('UPDATE activities SET status=?,reason=?,first_published=COALESCE(first_published,?) WHERE id=?', ('published' if approved else 'draft',data.get('reason',''),stamp() if approved else None,key))
                    self.notify(db,a['owner_id'],f'活动 #{key} 审核'+('通过' if approved else '驳回：'+data['reason']))
                else:
                    self.owner(user,a) if user['role']!='admin' else self.admin(user)
                    if action=='submit_activity':
                        require(a['status']=='draft' and parse(a['start'])>now(), '仅未来活动草稿可提交')
                        db.execute("UPDATE activities SET status='pending' WHERE id=?",(key,))
                    elif action=='unpublish_activity':
                        require(a['status']=='published' and not db.execute('SELECT 1 FROM registrations WHERE activity_id=?',(key,)).fetchone(), '仅无报名历史的已发布活动可下架修改')
                        db.execute("UPDATE activities SET status='draft' WHERE id=?",(key,))
                    else:
                        require(data.get('reason'), '取消或中止须填写原因')
                        require(a['status'] not in ('ended','cancelled'), '活动已结束或取消')
                        db.execute('UPDATE activities SET status=?,reason=? WHERE id=?', ('ended' if parse(a['start'])<=now() else 'cancelled',data['reason'],key))
                        for r in db.execute("SELECT * FROM registrations WHERE activity_id=? AND status!='completed' AND status!='cancelled'",(key,)).fetchall():
                            db.execute("UPDATE registrations SET status='cancelled' WHERE id=?",(r['id'],))
                            self.cancel_linked(db,r['id']); self.notify(db,r['user_id'],f'活动 #{key} 已取消/中止：'+data['reason'])
            elif action=='register':
                self.eligible(db,user); a=row(db,'activities',key); kind='registrations'
                existing=db.execute("SELECT id FROM registrations WHERE activity_id=? AND user_id=? AND status!='cancelled'",(key,user['id'])).fetchone()
                if existing: return {'id':existing['id'],'message':'已报名'}
                require(a['status']=='published' and now()<parse(a['start']) and now()<parse(a['deadline']), '活动尚未发布或报名已截止')
                count=db.execute("SELECT COUNT(*) FROM registrations WHERE activity_id=? AND status!='cancelled'",(key,)).fetchone()[0]
                require(count<a['capacity'], '活动已满员', 'CONFLICT',409)
                key=db.execute('INSERT INTO registrations(user_id,activity_id,created) VALUES(?,?,?)',(user['id'],key,stamp())).lastrowid
            elif action in ('cancel_registration','checkin','complete_registration','report_absence'):
                r=row(db,'registrations',key); a=row(db,'activities',r['activity_id']); kind='registrations'
                if action=='cancel_registration':
                    if r['user_id']==user['id']:
                        require(parse(a['start'])-now()>=timedelta(hours=24), '不足24小时，请联系活动领队办理例外取消')
                    else:
                        self.owner(user,a); require(data.get('reason'), '例外取消须记录理由')
                    require(r['status'] in ('registered','cancelled'), '当前状态不能取消')
                    db.execute("UPDATE registrations SET status='cancelled' WHERE id=?",(key,)); self.cancel_linked(db,key)
                    self.notify(db,r['user_id'],f'报名 #{key} 已取消：'+data.get('reason','用户取消'))
                else:
                    self.owner(user,a)
                    require(r['status']!='cancelled', '已取消报名不可操作')
                    if action=='checkin':
                        require(parse(a['start'])<=now(), '活动开始后才可签到')
                        require(data.get('reason'), '签到或更正须填写说明')
                        require(a['status'] in ('running','ended'), '活动当前不可签到')
                        require(r['status'] in ('registered','checked_in'), '当前状态不可签到')
                        require(not db.execute("SELECT 1 FROM violations WHERE kind='absence' AND object_id=? AND status!='revoked'",(key,)).fetchone(), '请先处理缺席核定记录再更正签到')
                        target=data.get('status','checked_in')
                        require(target in ('registered','checked_in'),'签到目标状态无效')
                        checkin=stamp(parse(data['checkin'])) if data.get('checkin') else r['checkin'] or stamp()
                        if target=='checked_in': require(parse(a['start'])<=parse(checkin)<=now(),'签到时间须在活动开始与当前时间之间')
                        summary=json.dumps({'before':{'status':r['status'],'checkin':r['checkin']},'after':{'status':target,'checkin':checkin if target=='checked_in' else None}},ensure_ascii=False)
                        db.execute('UPDATE registrations SET status=?,checkin=? WHERE id=?',(target,checkin if target=='checked_in' else None,key))
                    else:
                        require(a['status']=='ended', '活动结束后才可确认结果')
                        if action=='complete_registration':
                            require(r['status'] in ('checked_in','completed'), '仅签到者可确认完成')
                            db.execute("UPDATE registrations SET status='completed' WHERE id=?",(key,))
                        else:
                            require(r['status']=='registered' and data.get('evidence'), '须提供未签到者的缺席证据')
                            self.violation(db,r['user_id'],'absence',key,a['end'],data['evidence'],'pending')
            elif action=='save_equipment':
                require(user['role']=='leader', '需要领队权限', 'FORBIDDEN',403)
                fields=['asset','name','type','description','place','available_from','available_to']
                require(all(str(data.get(f,'')).strip() for f in fields), '请填写完整装备信息')
                require(parse(data['available_from'])<parse(data['available_to']), '服务开始须早于结束')
                require(not db.execute('SELECT 1 FROM equipment WHERE asset=? AND id!=?',(data['asset'],key or -1)).fetchone(), '资产编号重复','CONFLICT',409)
                values=[stamp(parse(data[f])) if f.startswith('available_') else data[f] for f in fields]
                if key:
                    e=row(db,'equipment',key); self.owner(user,e); require(e['status']=='pending','仅待审核装备可编辑')
                    db.execute('UPDATE equipment SET '+','.join(f+'=?' for f in fields)+',reason=NULL WHERE id=?',(*values,key))
                else:
                    key=db.execute('INSERT INTO equipment('+','.join(fields)+',owner_id) VALUES(?,?,?,?,?,?,?,?)',(*values,user['id'])).lastrowid
            elif action in ('review_equipment','equipment_state'):
                e=row(db,'equipment',key); kind='equipment'
                require(data.get('reason'), '请填写审核/状态变更说明')
                if action=='review_equipment':
                    self.admin(user); require(e['owner_id']!=user['id'] and e['status']=='pending','不可审核本人装备或非待审装备')
                    state='active' if data.get('approve') is True else 'pending'
                else:
                    self.owner(user,e) if user['role']!='admin' else self.admin(user)
                    state=data.get('status'); require(state in ('active','maintenance','retired'), '装备状态无效')
                    require(e['status']!='pending' and e['status']!='retired', '待审或停用装备不可变更')
                db.execute('UPDATE equipment SET status=?,reason=? WHERE id=?',(state,data['reason'],key))
                self.notify(db,e['owner_id'],f'装备 #{key}：{state}，'+data['reason'])
                if state in ('maintenance','retired'): self.risk(db,key,'装备维修或停用，请联系管理员取消；替换须另行征得同意')
                if state=='active': self.clear_risk(db,key)
            elif action=='reserve':
                operation=data.get('operation_id')
                signature=json.dumps({k:v for k,v in data.items() if k!='operation_id'},sort_keys=True)
                if operation:
                    require(isinstance(operation,str) and len(operation)<=100,'重试标识格式无效')
                    previous=db.execute('SELECT * FROM operations WHERE user_id=? AND token=?',(user['id'],operation)).fetchone()
                    if previous:
                        require(previous['signature']==signature,'同一重试标识不可用于不同请求','CONFLICT',409)
                        return json.loads(previous['result'])
                self.eligible(db,user); start,end=parse(data.get('start')),parse(data.get('end'))
                require(now()<=start<end, '取用时间须在未来且早于归还时间')
                ids=data.get('equipment_ids'); require(isinstance(ids,list) and 0<len(ids)<=50 and len(set(ids))==len(ids), '请选择不重复的装备实例')
                registration=data.get('registration_id')
                if registration:
                    r=row(db,'registrations',registration); a=row(db,'activities',r['activity_id'])
                    require(r['user_id']==user['id'] and r['status'] in ('registered','checked_in') and a['status'] in ('published','running'), '关联报名无效或不属于本人')
                    require(start<=parse(a['start']) and end>=parse(a['end']), '预约区间须覆盖整个活动')
                keys=[]
                for eid in ids:
                    e=row(db,'equipment',eid)
                    require(e['status']=='active' and parse(e['available_from'])<=start and end<=parse(e['available_to']), '装备未在役或超出服务时段','CONFLICT',409)
                    conflict=db.execute("SELECT 1 FROM reservations WHERE equipment_id=? AND (status='overdue' OR (status='borrowed' AND end<?) OR (status IN ('reserved','borrowed') AND start<? AND end>?))",(eid,stamp(),stamp(end),stamp(start))).fetchone()
                    require(not conflict,'装备时段冲突或逾期未归还','CONFLICT',409)
                    keys.append(db.execute('INSERT INTO reservations(user_id,equipment_id,registration_id,start,end,created) VALUES(?,?,?,?,?,?)',(user['id'],eid,registration,stamp(start),stamp(end),stamp())).lastrowid)
                for rid in keys: self.audit(db,user,action,'reservations',rid,'创建预约',request)
                result={'ids':keys,'message':'全部预约成功'}
                if operation:
                    db.execute('INSERT INTO operations VALUES(?,?,?,?)',(user['id'],operation,signature,json.dumps(result)))
                return result
            elif action in ('cancel_reservation','borrow','return'):
                r=row(db,'reservations',key); e=row(db,'equipment',r['equipment_id']); kind='reservations'
                if action=='cancel_reservation':
                    require(r['user_id']==user['id'] or user['role']=='admin','只能取消本人预约','FORBIDDEN',403)
                    require(r['status'] in ('reserved','cancelled'),'已借出装备须归还')
                    db.execute("UPDATE reservations SET status='cancelled' WHERE id=?",(key,)); self.notify(db,r['user_id'],f'预约 #{key} 已取消')
                else:
                    self.owner(user,e)
                    if action=='borrow':
                        if r['status'] in ('borrowed','overdue'): return {'id':key,'message':'已记录借出'}
                        self.eligible(db,row(db,'users',r['user_id']))
                        require(r['status']=='reserved' and parse(r['start'])<=now()<min(parse(r['end']),parse(r['start'])+timedelta(hours=2)), '不在可取用时段或预约已取消')
                        require(e['status']=='active','装备不在役')
                        require(not db.execute("SELECT 1 FROM reservations WHERE equipment_id=? AND status IN ('borrowed','overdue')",(e['id'],)).fetchone(),'实物尚未归还','CONFLICT',409)
                        require(data.get('note'), '请记录实物及借用人核验说明')
                        db.execute("UPDATE reservations SET status='borrowed',borrowed=?,note=? WHERE id=?",(stamp(),data['note'],key))
                    else:
                        if r['status']=='completed': return {'id':key,'message':'已记录归还'}
                        require(r['status'] in ('borrowed','overdue'),'仅借用中的装备可归还')
                        require(data.get('condition') in ('good','damaged') and data.get('note'),'请填写完好情况与验收说明')
                        if now()>parse(r['end']): self.violation(db,r['user_id'],'overdue',key,r['end'],'实际归还时间超过应还时间','effective')
                        db.execute("UPDATE reservations SET status='completed',returned=?,condition=?,note=? WHERE id=?",(stamp(),data['condition'],data['note'],key))
                        if data['condition']=='damaged':
                            db.execute("UPDATE equipment SET status='maintenance' WHERE id=?",(e['id'],)); self.risk(db,e['id'],'装备归还报损，等待维修')
                            self.violation(db,r['user_id'],'damage',key,stamp(),data['note'],'pending')
                    self.notify(db,r['user_id'],f'预约 #{key} '+('已借出' if action=='borrow' else '已验收归还'))
                    if action=='return': self.clear_risk(db,e['id'])
            elif action=='review_violation':
                self.admin(user); v=row(db,'violations',key); require(v['status']=='pending' and data.get('reason'),'仅可核定待处理违规，须填写理由')
                state='effective' if data.get('approve') is True else 'revoked'
                db.execute('UPDATE violations SET status=?,notified=? WHERE id=?',(state,stamp(),key)); self.restrict(db,v['user_id'])
                self.notify(db,v['user_id'],f'违规 #{key} 核定为 {state}：'+data['reason'])
                summary=data['reason']
            elif action=='appeal':
                v=row(db,'violations',key)
                require(v['user_id']==user['id'],'只能申诉本人违规','FORBIDDEN',403)
                require(v['status']=='effective' and now()<=parse(v['notified'])+timedelta(days=7) and data.get('reason'),'须在生效通知7天内填写申诉理由')
                require(not db.execute('SELECT 1 FROM appeals WHERE violation_id=?',(key,)).fetchone(),'已提交申诉','CONFLICT',409)
                key=db.execute('INSERT INTO appeals(violation_id,user_id,reason,created) VALUES(?,?,?,?)',(key,user['id'],data['reason'],stamp())).lastrowid
            elif action=='review_appeal':
                self.admin(user,data); a=row(db,'appeals',key)
                require(a['status']=='pending' and data.get('reason'),'须填写待处理申诉的裁定理由')
                supported=data.get('approve') is True
                db.execute('UPDATE appeals SET status=?,decision=? WHERE id=?',('supported' if supported else 'rejected',data['reason'],key))
                if supported:
                    db.execute("UPDATE violations SET status='revoked' WHERE id=?",(a['violation_id'],))
                    for restriction in db.execute('SELECT * FROM restrictions WHERE user_id=? AND revoked=0 AND end>?',(a['user_id'],stamp())).fetchall():
                        effective=sum(row(db,'violations',i)['status']=='effective' for i in json.loads(restriction['basis']))
                        if effective<3: db.execute('UPDATE restrictions SET revoked=1 WHERE id=?',(restriction['id'],))
                self.notify(db,a['user_id'],f'申诉 #{key} '+('已支持' if supported else '已驳回')+'：'+data['reason']); summary=data['reason']
            elif action=='manage_user':
                self.admin(user,data); target=row(db,'users',key)
                require(target['id']!=user['id'] and target['role']!='admin','不可修改自己或其他管理员')
                role=data.get('role',target['role']); active=data.get('active',target['active'])
                require(role in ('user','leader') and active in (0,1),'角色或状态无效')
                if target['role']=='leader' and (role!='leader' or not active):
                    require(not db.execute("SELECT 1 FROM activities WHERE owner_id=? AND status NOT IN ('ended','cancelled') UNION ALL SELECT 1 FROM equipment WHERE owner_id=? AND status!='retired' UNION ALL SELECT 1 FROM reservations r JOIN equipment e ON e.id=r.equipment_id WHERE e.owner_id=? AND r.status IN ('reserved','borrowed','overdue')",(key,key,key)).fetchone(),'领队尚有活动或装备责任，须先移交')
                db.execute('UPDATE users SET role=?,active=? WHERE id=?',(role,active,key))
                self.notify(db,key,'管理员更新了你的角色或账号状态')
            elif action=='transfer':
                self.admin(user,data); kind=data.get('type'); require(kind in ('activities','equipment'),'移交类型无效')
                row(db,kind,key); target=row(db,'users',data.get('owner_id'))
                require(target['role']=='leader' and target['active'],'新负责人须为有效领队')
                db.execute(f'UPDATE {kind} SET owner_id=? WHERE id=?',(target['id'],key)); self.notify(db,target['id'],f'收到责任移交：{kind} #{key}')
            elif action=='read_notification':
                n=row(db,'notifications',key); require(n['user_id']==user['id'],'无权限','FORBIDDEN',403)
                db.execute('UPDATE notifications SET read=1 WHERE id=?',(key,))
            else:
                raise DomainError('NOT_FOUND','未知操作',404)
            self.audit(db,user,action,kind,key,summary+(': '+str(data.get('reason','')) if data.get('reason') else ''),request)
            return {'id':key,'message':'操作成功'}

    def audits(self, user, filters):
        with self.database.read() as db: user=row(db,'users',user['id'])
        self.admin(user)
        clauses=[]; values=[]
        for param,column in [('actor_id','actor_id'),('type','object_type'),('id','object_id')]:
            if filters.get(param): clauses.append(column+'=?'); values.append(filters[param])
        for param,operator in [('start','>='),('end','<')]:
            if filters.get(param): clauses.append('created'+operator+'?'); values.append(stamp(parse(filters[param])))
        offset=int(filters.get('offset',0));require(offset>=0,'分页位置无效')
        with self.database.read() as db:
            return [dict(r) for r in db.execute('SELECT * FROM audit'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY id DESC LIMIT 100 OFFSET ?',(*values,offset))]

    def statistics(self, user, start, end):
        with self.database.read() as db: user=row(db,'users',user['id'])
        self.admin(user); start,end=stamp(parse(start)),stamp(parse(end)); require(start<end,'统计区间无效')
        with self.database.read() as db:
            definitions={'首次发布活动':('activities','first_published',''), '成功报名人次':('registrations','created',''), '其中已取消报名':('registrations','created'," AND status='cancelled'"), '完成借还':('reservations','returned'," AND status='completed'"), '有效违规':('violations','event_time'," AND status='effective'"), '新增用户':('users','created','')}
            return {name:db.execute(f'SELECT COUNT(*) FROM {table} WHERE {field}>=? AND {field}<?'+extra,(start,end)).fetchone()[0] for name,(table,field,extra) in definitions.items()}
