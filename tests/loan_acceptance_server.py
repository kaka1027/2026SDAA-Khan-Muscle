"""Isolated HTTP fixture with a deterministic server clock for the loan screenshots."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from app import seed
from controllers.http import Server
from models import platform
from models.database import Database


clock_file = Path(sys.argv[3])


def fixture_now():
    return datetime.fromisoformat(clock_file.read_text(encoding='ascii')).astimezone(timezone.utc)


platform.now = fixture_now
database = Database(sys.argv[2])
seed(database)
model = platform.Platform(database)
with database.transaction() as db:
    owner = db.execute("SELECT id FROM users WHERE account='leader@example.test'").fetchone()['id']
    borrower = db.execute("SELECT id FROM users WHERE account='user@example.test'").fetchone()['id']
    db.execute(
        'INSERT INTO users(account,name,password,role,created) VALUES(?,?,?,?,?)',
        ('loan-second@example.test','验收借用人',platform.password_hash('TrailDemo2026!'),'user',platform.stamp()),
    ).lastrowid
    assets = [
        ('CASE-01','可调节哑铃'),('CASE-02','防滑训练垫'),('CASE-03','力量训练弹力带'),
        ('CASE-04','轻量登山杖'),('CASE-05','户外头灯'),('CASE-06','徒步背包'),
        ('CASE-07','备用训练垫'),('CASE-08','备用哑铃'),('CASE-09','备用弹力带'),
        ('CASE-10','备用头灯'),('CASE-11','交接测试背包'),('CASE-12','交接测试登山杖')
    ]
    for asset, name in assets:
        db.execute(
            'INSERT INTO equipment(owner_id,asset,name,type,description,place,available_from,available_to,status) '
            'VALUES(?,?,?,?,?,?,?,?,?)',
            (owner,asset,name,'训练器材','验收用实物记录','校园运动中心 · 器材借还处',
             platform.stamp(fixture_now()-timedelta(days=1)),
             platform.stamp(fixture_now()+timedelta(days=60)),'active'),
        )
    # Two prior violations make this receipt correction exercise the SRS D01 threshold.
    for reference in (991, 992):
        model.violation(db,borrower,'overdue',reference,
                        platform.stamp(fixture_now()-timedelta(days=1)),'验收前置条件','effective')


class FixturePlatform(platform.Platform):
    def snapshot(self, user, paging=None):
        self.tick()
        return super().snapshot(user, paging)


with Server(('127.0.0.1', int(sys.argv[1])), FixturePlatform(database), True) as server:
    print(f'Loan acceptance: http://127.0.0.1:{server.server_port}', flush=True)
    server.serve_forever()
