"""Fictional, opt-in walkthrough records; never overwrite existing business data."""
from datetime import timedelta
import json
from models.messages import payload
from models.platform import BEIJING, now, stamp


def seed_trip_map(database):
    with database.transaction() as db:
        db.execute('CREATE TABLE IF NOT EXISTS demo_versions(version TEXT PRIMARY KEY)')
        version = 'muscle-trip-map-v1'
        if db.execute('SELECT 1 FROM demo_versions WHERE version=?', (version,)).fetchone():
            return
        user = db.execute("SELECT id FROM users WHERE account='user@example.test'").fetchone()
        leader = db.execute("SELECT id FROM users WHERE account='leader@example.test'").fetchone()
        if not user or not leader:
            return
        current = now()
        outings = [
            ('白云山 · 山脚热身徒步', '白云山风景区公交站', '白云山风景区公交站 → 南门', 'hiking', 2),
            ('大学城中心湖 · 湖畔健走', '广州自行车轮滑极限运动中心', '广州自行车轮滑极限运动中心 → 中心湖环湖步道', 'walking', 4),
            ('火炉山 · 南门森林徒步', '火炉山森林公园南门停车场', '火炉山森林公园南门停车场 → 南坡步道', 'hiking', 6),
        ]
        for title, place, route, sport_type, days in outings:
            start = (current.astimezone(BEIJING) + timedelta(days=days)).replace(hour=9, minute=0, second=0, microsecond=0)
            end = start + timedelta(hours=2)
            activity = db.execute(
                '''INSERT INTO activities
                   (owner_id,title,description,route,place,start,end,deadline,difficulty,capacity,safety,status,created,first_published,sport_type)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (leader['id'], title, '教学演示：用于体验行程地图。', route, place, stamp(start), stamp(end),
                 stamp(start-timedelta(hours=2)), '入门', 12, '请穿防滑鞋、自备饮水；雨天留意领队通知。',
                 'published', stamp(current), stamp(current), sport_type),
            ).lastrowid
            db.execute('INSERT INTO registrations(user_id,activity_id,status,created) VALUES(?,?,?,?)',
                       (user['id'], activity, 'registered', stamp(current)))
        db.execute('INSERT INTO demo_versions VALUES(?)', (version,))


def seed_walkthrough(database):
    with database.transaction() as db:
        db.execute('CREATE TABLE IF NOT EXISTS demo_versions(version TEXT PRIMARY KEY)')
        if db.execute("SELECT 1 FROM demo_versions WHERE version='muscle-walkthrough-v1'").fetchone():
            return
        user = db.execute("SELECT id FROM users WHERE account='user@example.test'").fetchone()
        leader = db.execute("SELECT id FROM users WHERE account='leader@example.test'").fetchone()
        if not user or not leader:
            return
        uid, lid = user['id'], leader['id']
        t = now().replace(microsecond=0)
        def activity(title, days, status, sport_type):
            start = t + timedelta(days=days)
            return db.execute('INSERT INTO activities(owner_id,title,description,route,place,start,end,deadline,difficulty,capacity,safety,status,created,first_published,sport_type) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (lid,title,'教学演示：领队指导热身、分组训练与拉伸放松。','热身区 → 力量训练区 → 拉伸区','校园运动中心 · 综合训练区',stamp(start),stamp(start+timedelta(hours=2)),stamp(start-timedelta(hours=2)),'入门',12,'请按自身能力选择重量，先热身；不适时立即停止并联系领队。',status,stamp(start-timedelta(days=3)),stamp(start-timedelta(days=2)),sport_type)).lastrowid
        def equipment(asset,name,kind):
            existing=db.execute('SELECT id FROM equipment WHERE asset=?',(asset,)).fetchone()
            if existing:return existing['id']
            return db.execute('INSERT INTO equipment(owner_id,asset,name,type,description,place,available_from,available_to,status) VALUES(?,?,?,?,?,?,?,?,?)',
                (lid,asset,name,kind,'教学演示：使用前检查，使用后清洁并由领队验收。','校园运动中心 · 器材借还处',stamp(t-timedelta(days=30)),stamp(t+timedelta(days=365)),'active')).lastrowid
        dumbbell=equipment('DEMO-DB-01','可调节哑铃 · 2–10 kg','哑铃')
        mat=equipment('DEMO-MAT-01','防滑训练垫','训练垫')
        band=equipment('DEMO-BAND-01','力量训练弹力带','弹力带')
        upcoming=activity('力量入门 · 全身基础训练',3,'published','strength')
        finished=activity('核心稳定 · 周中训练课',-4,'ended','core')
        cancelled=activity('周末循环训练 · 已取消示例',5,'cancelled','strength')
        def registration(aid,status,days):
            return db.execute('INSERT INTO registrations(user_id,activity_id,status,created,checkin) VALUES(?,?,?,?,?)',
                (uid,aid,status,stamp(t+timedelta(days=days-2)),stamp(t+timedelta(days=days)) if status=='completed' else None)).lastrowid
        upcoming_reg=registration(upcoming,'registered',3)
        completed_reg=registration(finished,'completed',-4)
        cancelled_reg=registration(cancelled,'cancelled',5)
        def booking(eid,reg,days,status,note,late=False):
            start=t+timedelta(days=days)
            end=start+timedelta(hours=3)
            return db.execute('INSERT INTO reservations(user_id,equipment_id,registration_id,start,end,status,created,borrowed,returned,condition,note) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (uid,eid,reg,stamp(start),stamp(end),status,stamp(start-timedelta(days=1)),stamp(start) if status=='completed' else None,stamp(end+timedelta(minutes=30) if late else end-timedelta(minutes=10)) if status=='completed' else None,'good' if status=='completed' else None,note)).lastrowid
        pending=booking(dumbbell,upcoming_reg,3,'reserved','教学演示：请携带预约记录到器材借还处取用。')
        booking(mat,upcoming_reg,3,'reserved','教学演示：关联训练课程预约。')
        booking(band,completed_reg,-4,'completed','教学演示：已清洁，完好归还。')
        booking(mat,cancelled_reg,5,'cancelled','教学演示：活动取消，关联器材预约同步释放。')
        late=booking(dumbbell,None,-2,'completed','教学演示：迟还30分钟，实物完好。',True)
        corrected=booking(band,None,-6,'completed','教学演示：已按时归还，原交接时间录入有误。')
        violations=[]
        for rid,days,status,evidence in [(late,-2,'effective','教学演示：应还后30分钟归还，交接记录已核实。'),(corrected,-6,'revoked','教学演示：系统原归还时间录入错误，申诉后撤销。')]:
            violations.append(db.execute('INSERT INTO violations(user_id,kind,object_id,event_time,evidence,status,notified) VALUES(?,?,?,?,?,?,?)',
                (uid,'overdue',rid,stamp(t+timedelta(days=days,hours=3)),evidence,status,stamp(t+timedelta(days=days,hours=4)))).lastrowid)
        db.execute('INSERT INTO appeals(violation_id,user_id,reason,status,decision,created) VALUES(?,?,?,?,?,?)',
            (violations[1],uid,'教学演示：请复核领队签收时间，我已按时归还。','supported','教学演示：核对签收记录确认按时归还，撤销本次违规。',stamp(t-timedelta(days=5))))
        messages=[
            ('欢迎加入 K’s Muscle！这些带“教学演示”的行程与消息展示完整借还流程，均为虚构数据。',False),
            (f'报名 #{upcoming_reg} 已成功：力量入门 · 全身基础训练。请提前热身。',False),
            (f'预约 #{pending} 已确认：可调节哑铃。请按预约时间到器材借还处取用。',False),
            ('教学演示：核心稳定课程已完成，弹力带已验收归还。',True),
            ('教学演示：周末循环训练已取消，未借出的关联器材预约同步取消。',True),
            (f'违规记录 #{violations[0]}：overdue，状态 effective，首次查看详情后开始计算申诉期',False),
            ('教学演示：申诉已支持。核实按时归还，相关违规已撤销，不计入有效违规。',True),
        ]
        for index,(message,read) in enumerate(messages):
            key,params=payload(message)
            db.execute('INSERT INTO notifications(user_id,message,created,read,message_key,message_params) VALUES(?,?,?,?,?,?)',
                (uid,message,stamp(t-timedelta(hours=index*3)),int(read),key,json.dumps(params,ensure_ascii=False)))
        db.execute('INSERT INTO audit(actor_id,role,created,action,object_type,object_id,request_id,summary,result) VALUES(?,?,?,?,?,?,?,?,?)',
            (lid,'leader',stamp(t),'demo_seed','activities',upcoming,'demo-walkthrough-v1','初始化虚构教学示例，不代表真实业务操作','success'))
        db.execute("INSERT INTO demo_versions VALUES('muscle-walkthrough-v1')")
