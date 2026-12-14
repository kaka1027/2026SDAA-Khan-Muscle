"""Real elapsed-time HTTP acceptance. Never substitutes a short run for 600/7200s."""
import argparse
import concurrent.futures
import json
import hashlib
import platform
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import timedelta
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import seed
from controllers.http import Server
from models.database import Database
from models.platform import Platform, now, stamp


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seconds',type=int,default=7200)
    parser.add_argument('--output',default='.tmp/endurance')
    args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=True)
    source_digest=hashlib.sha256(b''.join(path.read_bytes() for path in sorted(Path('src').rglob('*.py')))).hexdigest()
    database=Database(root/'workload.sqlite3');seed(database)
    model=Platform(database)
    with database.transaction() as db:
        if db.execute('SELECT COUNT(*) FROM activities').fetchone()[0]!=3:
            raise RuntimeError('Use a new output directory for each run')
        template=dict(db.execute('SELECT * FROM activities LIMIT 1').fetchone())
        for i in range(97):
            db.execute('INSERT INTO activities(owner_id,title,description,route,place,start,end,deadline,difficulty,capacity,safety,status,created,first_published) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (2,f'Load activity {i}','test','route','place',template['start'],template['end'],template['deadline'],'easy',10000,'test','published',stamp(),stamp()))
        db.execute('UPDATE activities SET capacity=10000')
        for i in range(196):
            db.execute("INSERT INTO equipment(owner_id,asset,name,type,description,place,available_from,available_to,status) VALUES(?,?,?,?,?,?,?,?, 'active')",(2,f'LOAD-{i}',f'Equipment {i}','test','test','test',stamp(),stamp(now()+timedelta(days=365))))
        hashed=db.execute('SELECT password FROM users LIMIT 1').fetchone()[0]
        users=[]
        for i in range(100):
            uid=db.execute("INSERT INTO users(account,name,password,created) VALUES(?,?,?,?)",(f'load{i}@example.test',f'Load {i}',hashed,stamp())).lastrowid
            token=f'acceptance-session-{i}'
            db.execute('INSERT INTO sessions(token,user_id,expires,last_seen) VALUES(?,?,?,?)',(token,uid,stamp(now()+timedelta(hours=12)),stamp()))
            users.append((uid,token))
        for i in range(10000):
            db.execute("INSERT INTO reservations(user_id,equipment_id,start,end,status,created,returned,condition) VALUES(?,?,?,?, 'completed',?,?, 'good')",(users[i%100][0],i%200+1,stamp(now()-timedelta(days=10,hours=1)),stamp(now()-timedelta(days=10)),stamp(now()-timedelta(days=11)),stamp(now()-timedelta(days=10))))
    server=Server(('127.0.0.1',0),model,True)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    stop=threading.Event()
    def scheduler():
        while not stop.wait(15):model.tick()
    threading.Thread(target=scheduler,daemon=True).start()
    started=time.monotonic();utc=stamp();lock=threading.Lock();samples=[]
    def worker(index):
        rng=random.Random(index);iteration=0
        while time.monotonic()-started<args.seconds:
            elapsed=time.monotonic()-started
            # First ten minutes: 100 simultaneous virtual users, one request/user/sec.
            # Thereafter keep four users continuously active for the stability run.
            if elapsed>=600 and index>=4:return
            cycle=iteration%20;kind='browse' if cycle<14 else 'register' if cycle<17 else 'reserve'
            body=None;path='/api/state'
            if kind=='register':path='/api/commands/register';body={'id':rng.randrange(1,101)}
            if kind=='reserve':
                begin=now()+timedelta(days=30,minutes=iteration*10)
                path='/api/commands/reserve';body={'equipment_ids':[index+1],'start':stamp(begin),'end':stamp(begin+timedelta(minutes=5)),'operation_id':f'{index}-{iteration}'}
            request=urllib.request.Request(f'http://127.0.0.1:{server.server_port}'+path,data=json.dumps(body).encode() if body else None,headers={'Cookie':'session='+users[index][1],'Content-Type':'application/json','X-Requested-With':'TrailTogether'})
            before=time.monotonic();status=0
            try:
                with urllib.request.urlopen(request,timeout=20) as response:response.read();status=response.status
            except urllib.error.HTTPError as error:status=error.code;error.close()
            except Exception:status=0
            duration=time.monotonic()-before
            with lock:samples.append({'elapsed':round(before-started,3),'user':index,'kind':kind,'seconds':round(duration,6),'status':status})
            iteration+=1
            stop.wait(max(0,(1 if elapsed<600 else 10)-duration))
    pool=concurrent.futures.ThreadPoolExecutor(100)
    futures=[pool.submit(worker,i) for i in range(100)]
    try:
        while any(not future.done() for future in futures):
            (root/'progress.json').write_text(json.dumps({'started':utc,'elapsed_seconds':round(time.monotonic()-started),'requests':len(samples),'required_seconds':args.seconds}),encoding='utf-8')
            stop.wait(10)
        for future in futures:future.result()
    finally:
        stop.set();pool.shutdown();server.shutdown();server.server_close();thread.join()
    elapsed=time.monotonic()-started
    with database.read() as db:
        integrity=db.execute('PRAGMA integrity_check').fetchone()[0]
        foreign_keys=[tuple(r) for r in db.execute('PRAGMA foreign_key_check')]
        overlaps=db.execute("SELECT COUNT(*) FROM reservations a JOIN reservations b ON a.id<b.id AND a.equipment_id=b.equipment_id AND a.start<b.end AND a.end>b.start WHERE a.status IN ('reserved','borrowed','overdue') AND b.status IN ('reserved','borrowed','overdue')").fetchone()[0]
        over_capacity=db.execute("SELECT COUNT(*) FROM activities a WHERE (SELECT COUNT(*) FROM registrations r WHERE r.activity_id=a.id AND r.status!='cancelled')>a.capacity").fetchone()[0]
    perf=[s for s in samples if s['elapsed']<600]
    def p95(kind):
        values=sorted(s['seconds'] for s in perf if s['kind']==kind)
        return values[min(len(values)-1,int(len(values)*.95))] if values else None
    errors=sum(s['status']!=200 for s in perf)/max(1,len(perf))
    report={'started':utc,'finished':stamp(),'elapsed_seconds':elapsed,'environment':platform.platform(),'python':sys.version,'virtual_users':100,'initial_activities':100,'initial_equipment':200,'initial_history':10000,'mix':'70/15/15, deterministic 20-request cycles','pacing':'1 request/user/second; 4 users/10seconds after first 600s','performance_seconds':min(600,elapsed),'p95':{k:p95(k) for k in ('browse','register','reserve')},'error_fraction':errors,'integrity':integrity,'foreign_key_errors':foreign_keys,'overlaps':overlaps,'over_capacity':over_capacity,'requests':len(samples)}
    report['performance_pass']=elapsed>=600 and errors<=.01 and all(report['p95'][k] is not None and report['p95'][k]<=(3 if k=='browse' else 1) for k in report['p95']) and not overlaps and not over_capacity
    report['stability_pass']=elapsed>=7200 and all(s['status']==200 for s in samples) and integrity=='ok' and not foreign_keys and not overlaps and not over_capacity
    report['actual_mix_counts']={kind:sum(s['kind']==kind for s in perf) for kind in ('browse','register','reserve')}
    report['sqlite_version']=__import__('sqlite3').sqlite_version
    report['source_sha256']=source_digest
    (root/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (root/'requests.jsonl').open('w',encoding='utf-8') as out:
        for sample in samples:out.write(json.dumps(sample)+'\n')
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
