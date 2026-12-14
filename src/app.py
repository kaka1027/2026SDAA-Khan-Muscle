"""Run from repository root: python src/app.py --demo."""
import argparse
import getpass
import json
import logging
import os
import smtplib
import ssl
import threading
from datetime import timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.request import Request, urlopen

from controllers.http import Server
from models.database import Database
from models.platform import Platform, now, password_hash, stamp
from models.demo import seed_trip_map, seed_walkthrough


def send_verification_code(account, code):
    if '@' not in account:
        endpoint = os.environ.get('MUSCLE_SMS_URL','')
        token = os.environ.get('MUSCLE_SMS_TOKEN')
        if not endpoint.startswith('https://') or not token:
            raise ValueError('SMS channel unavailable')
        request = Request(endpoint,json.dumps({'phone':account,'code':code}).encode(),
                          {'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
        with urlopen(request,timeout=10):
            return
    host = os.environ.get('MUSCLE_SMTP_HOST')
    sender = os.environ.get('MUSCLE_SMTP_FROM')
    if not host or not sender:
        raise ValueError('Verification channel unavailable')
    message = EmailMessage()
    message['From'], message['To'] = sender, account
    message['Subject'] = 'K’s Muscle 验证码'
    message.set_content(f'您的验证码为 {code}，5 分钟内有效。')
    with smtplib.SMTP_SSL(host,int(os.environ.get('MUSCLE_SMTP_PORT','465')),timeout=10,context=ssl.create_default_context()) as smtp:
        if os.environ.get('MUSCLE_SMTP_USER'):
            smtp.login(os.environ['MUSCLE_SMTP_USER'],os.environ['MUSCLE_SMTP_PASSWORD'])
        smtp.send_message(message)


def seed(database):
    with database.transaction() as db:
        if db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            return
        for account,name,role in [('admin@example.test','林管理员','admin'),('leader@example.test','陈领队','leader'),('user@example.test','李同学','user')]:
            db.execute('INSERT INTO users(account,name,password,role,created) VALUES(?,?,?,?,?)',(account,name,password_hash('TrailDemo2026!'),role,stamp()))
        start=now()+timedelta(days=3)
        for title,route,place,difficulty,days,sport_type in [
            ('一起走进山野 · 白云山轻徒步','南门 → 蒲谷 → 摩星岭 → 西门','白云山南门游客中心','入门',0,'hiking'),
            ('湖畔晨行 · 发现城市另一面','大学城绿道环线，全程 8 公里','中心湖地铁站 B 出口','轻松',2,'walking'),
            ('山脊上的风 · 周末进阶计划','火炉山南坡 → 山顶 → 森林公园','火炉山森林公园南门','进阶',4,'hiking'),
        ]:
            s=start+timedelta(days=days)
            db.execute('INSERT INTO activities(owner_id,title,description,route,place,start,end,deadline,difficulty,capacity,safety,status,created,first_published,sport_type) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(2,title,'把周末交给自然。跟随领队放慢脚步，结识一起出发的伙伴。',route,place,stamp(s),stamp(s+timedelta(hours=5)),stamp(s-timedelta(hours=2)),difficulty,12,'请穿防滑鞋、自备饮水；雷雨天气取消，听从领队安排。','published',stamp(),stamp(),sport_type))
        for asset,name,kind in [('TR-001','轻量登山杖 · 双杖','登山杖'),('BP-001','30L 轻徒步背包','背包'),('HL-001','户外充电头灯','照明'),('TR-002','碳纤维登山杖','登山杖')]:
            db.execute('INSERT INTO equipment(owner_id,asset,name,type,description,place,available_from,available_to,status) VALUES(?,?,?,?,?,?,?,?,?)',(2,asset,name,kind,'出发前由领队检查，使用后请清洁并线下归还。','白云山南门装备交接点',stamp(now()-timedelta(days=1)),stamp(now()+timedelta(days=365)),'active'))


def main():
    parser=argparse.ArgumentParser(description='户外活动与共享装备 MVC 平台')
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8000)
    parser.add_argument('--database',default=str(Path(__file__).parent/'data'/'platform.sqlite3'))
    parser.add_argument('--demo',action='store_true',help='仅本机教学：初始化演示账号并启用重置测试通道')
    parser.add_argument('--init-admin',action='store_true',help='交互式初始化首位管理员后退出；密码不出现在命令行或日志中')
    parser.add_argument('--no-walkthrough',action='store_true',help='不填充演示行程，用于独立自动化测试')
    args=parser.parse_args()
    if args.demo and args.host not in ('127.0.0.1','localhost','::1'):
        parser.error('教学通道仅允许绑定本机地址')
    database=Database(args.database)
    if args.init_admin:
        if args.demo: parser.error('初始化管理员不能同时启用演示账号')
        password=getpass.getpass('Admin password (10-128 characters): ')
        if password!=getpass.getpass('Confirm password: '): parser.error('两次密码不一致')
        Platform(database).initialize_admin(input('Admin email: '),input('Admin name: '),password)
        print('Administrator initialized.')
        return
    if args.demo:
        seed(database)
        if not args.no_walkthrough:
            seed_walkthrough(database)
            seed_trip_map(database)
    model=Platform(database,send_verification_code if os.environ.get('MUSCLE_SMTP_HOST') or os.environ.get('MUSCLE_SMS_URL') else None)
    server=Server((args.host,args.port),model,args.demo)
    stopped=threading.Event()
    def scheduler():
        while not stopped.wait(15):
            try: model.run_scheduler()
            except Exception: logging.exception('Scheduler failed')
    worker=threading.Thread(target=scheduler,daemon=True); worker.start()
    print(f'TrailTogether: http://{args.host}:{server.server_port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: stopped.set(); server.server_close()


if __name__=='__main__':
    logging.basicConfig(level=logging.INFO)
    main()
