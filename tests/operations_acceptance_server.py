"""Run either source revision against the same fictional operations records."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'src'))
from app import seed
from controllers.http import Server
from models import platform
from models.database import Database
from models.demo import seed_walkthrough
from models.messages import payload


fixed = datetime.fromisoformat('2026-12-16T14:00:00+08:00')
platform.now = lambda: fixed
sys.modules['models.demo'].now = platform.now
database = Database(sys.argv[2])
seed(database)
seed_walkthrough(database)

with database.transaction() as db:
    def at(hours):
        return platform.stamp(fixed + timedelta(hours=hours))

    owner = db.execute("SELECT id FROM users WHERE role='leader'").fetchone()['id']
    borrower = db.execute("SELECT id FROM users WHERE role='user'").fetchone()['id']
    asset = db.execute("SELECT * FROM equipment WHERE asset='TR-001'").fetchone()
    updated = {field: asset[field] for field in platform.EQUIPMENT_FIELDS}
    updated['place'] = '白云山南门游客中心 · 器材服务台'
    db.execute(
        "INSERT INTO equipment_revisions(equipment_id,details,status,created,submitted_by) VALUES(?,?,'pending',?,?)",
        (asset['id'], json.dumps(updated, ensure_ascii=False), at(-1), owner))
    for code, start, end, status, borrowed, received in [
        ('TR-001', -1, 2, 'reserved', None, None),
        ('TR-002', -4, -1, 'overdue', at(-4), None),
        ('BP-001', -2, 1, 'borrowed', at(-2), at(-0.25)),
    ]:
        equipment_id = db.execute('SELECT id FROM equipment WHERE asset=?', (code,)).fetchone()['id']
        db.execute(
            'INSERT INTO reservations(user_id,equipment_id,start,end,status,created,borrowed,received) VALUES(?,?,?,?,?,?,?,?)',
            (borrower, equipment_id, at(start), at(end), status, at(-8), borrowed, received))
    activity = db.execute("SELECT id FROM activities WHERE status='published' ORDER BY id LIMIT 1").fetchone()['id']
    for status, hours in [('registered', -20), ('cancelled', -10)]:
        db.execute('INSERT INTO registrations(user_id,activity_id,status,created) VALUES(?,?,?,?)',
                   (borrower, activity, status, at(hours)))
    violation = db.execute("SELECT id FROM violations WHERE user_id=? AND status='effective'", (borrower,)).fetchone()['id']
    db.execute('INSERT INTO restrictions(user_id,start,end,basis) VALUES(?,?,?,?)',
               (borrower, at(-1), at(29 * 24), json.dumps([violation])))
    for message in (f'违规记录 #{violation}：overdue，状态 effective，首次查看详情后开始计算申诉期',
                    '30天内有效违规达到3次，暂停新增业务30天'):
        key, params = payload(message)
        db.execute('INSERT INTO notifications(user_id,message,created,message_key,message_params) VALUES(?,?,?,?,?)',
                   (borrower, message, at(-2), key, json.dumps(params, ensure_ascii=False)))
    for number in range(102):
        db.execute(
            'INSERT INTO audit(actor_id,role,created,action,object_type,object_id,request_id,summary,result) '
            'VALUES(?,?,?,?,?,?,?,?,?)',
            (owner, 'leader', at(0), 'activity_clock', 'activities', activity, f'operations-fixture-{number}',
             json.dumps({'before': 'published', 'after': 'running'}), 'success'))

with Server(('127.0.0.1', 0), platform.Platform(database), True) as server:
    print(f'Operations acceptance: http://127.0.0.1:{server.server_port}', flush=True)
    server.serve_forever()
