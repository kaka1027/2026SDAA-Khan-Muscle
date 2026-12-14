"""SRS acceptance rules through the real SQLite model and HTTP controller."""
import concurrent.futures
import base64
import http.cookiejar
import json
import sqlite3
import struct
import sys
import tempfile
import threading
import unittest
import uuid
import zlib
import urllib.error
import urllib.request
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import seed
from controllers.http import Server
from models.database import Database
from models.platform import DomainError, Platform, now, row, stamp


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Database(Path(self.temp.name)/'test.sqlite3')
        seed(self.database)
        self.model=Platform(self.database)
        with self.database.transaction() as db:
            self.admin=row(db,'users',1);self.leader=row(db,'users',2);self.user=row(db,'users',3)
            db.execute("INSERT INTO users(account,name,password,role,created) VALUES('second@example.test','第二位',?,'user',?)",(self.user['password'],stamp()))
            self.second=row(db,'users',4)
            self.activity=row(db,'activities',1)

    def tearDown(self):
        self.temp.cleanup()

    def cmd(self,action,data,user=None):
        return self.model.command(user or self.user,action,data,uuid.uuid4().hex)

    def reserve(self,ids=(1,),user=None,**extra):
        return self.cmd('reserve',{'equipment_ids':list(ids),'start':self.activity['start'],'end':self.activity['end'],**extra},user)

    def fetch(self,table):
        with self.database.transaction() as db:
            return [dict(x) for x in db.execute('SELECT * FROM '+table)]

    def test_role_and_object_boundaries(self):
        for action,data in [('review_activity',{'id':1,'approve':True}),('equipment_state',{'id':1,'status':'maintenance','reason':'x'}),('manage_user',{'id':4,'role':'leader','password':'TrailDemo2026!'})]:
            with self.assertRaises(DomainError) as caught:self.cmd(action,data)
            self.assertEqual(caught.exception.status,403)
        rid=self.reserve()['ids'][0]
        with self.assertRaises(DomainError): self.cmd('cancel_reservation',{'id':rid},self.second)
        self.assertEqual(self.model.snapshot(self.second)['reservations'],[])

    def test_bulk_read_only_marks_own_non_important_notifications(self):
        with self.database.transaction() as db:
            db.executemany('INSERT INTO notifications(user_id,message,created,message_key) VALUES(?,?,?,?)',
                           [(3,'ordinary',stamp(),'booking.cancelled')]*55+
                           [(3,'important',stamp(),'violation.created'),(3,'legacy',stamp(),None),
                            (4,'another account',stamp(),'booking.cancelled')])
            db.execute('UPDATE users SET active=0 WHERE id=3')
        before=self.model.snapshot(self.user,{'limit':1})
        self.assertEqual((before['other_unread'],before['important_unread']),(56,1))
        data={'operation_id':uuid.uuid4().hex}
        result=self.cmd('read_other_notifications',data)
        self.assertEqual(result['marked_read'],56)
        self.assertEqual(self.cmd('read_other_notifications',data),result)
        self.assertEqual(self.cmd('read_other_notifications',{})['marked_read'],0)
        after=self.model.snapshot(self.user,{'limit':1})
        self.assertEqual((after['other_unread'],after['important_unread']),(0,1))
        self.assertEqual(self.model.snapshot(self.second)['other_unread'],1)

    def test_activity_workflow(self):
        data={k:self.activity[k] for k in ('title','description','route','place','start','end','deadline','difficulty','capacity','safety')}
        key=self.cmd('save_activity',data,self.leader)['id']
        with self.assertRaises(DomainError):self.cmd('register',{'id':key})
        self.cmd('submit_activity',{'id':key},self.leader)
        self.cmd('review_activity',{'id':key,'approve':False,'reason':'需要补充路线'},self.admin)
        self.assertEqual(self.fetch('activities')[-1]['status'],'draft')
        self.cmd('submit_activity',{'id':key},self.leader)
        self.cmd('review_activity',{'id':key,'approve':True,'reason':'审核通过'},self.admin)
        self.cmd('register',{'id':key})
        with self.assertRaises(DomainError):self.cmd('save_activity',{**data,'id':key},self.leader)
        self.model.deliver_notifications()
        self.assertTrue(self.fetch('notifications'))

    def test_concurrent_last_place_and_registration_retry(self):
        with self.database.transaction() as db:db.execute('UPDATE activities SET capacity=1 WHERE id=1')
        def attempt(user):
            try:return self.cmd('register',{'id':1},user)
            except DomainError as e:return e.code
        with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,[self.user,self.second]))
        self.assertEqual(sum(isinstance(x,dict) for x in results),1)
        winner=self.user if isinstance(results[0],dict) else self.second
        self.cmd('register',{'id':1},winner)
        self.assertEqual(len(self.fetch('registrations')),1)

    def test_half_open_intervals_and_atomic_batch(self):
        self.reserve()
        self.reserve(user=self.second,start=self.activity['end'],end=stamp(now()+timedelta(days=4)))
        with self.assertRaises(DomainError):self.reserve((2,1),self.second)
        self.assertEqual(len(self.fetch('reservations')),2)
        self.assertFalse(any(r['equipment_id']==2 for r in self.fetch('reservations')))

    def test_concurrent_reservations(self):
        def attempt(user):
            try:return self.reserve(user=user)
            except DomainError as e:return e.code
        with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,[self.user,self.second]))
        self.assertEqual(sum(isinstance(x,dict) for x in results),1)
        self.assertEqual(len(self.fetch('reservations')),1)

    def test_reservation_retry_and_changed_payload(self):
        first=self.reserve(operation_id='retry-1')
        self.assertEqual(first,self.reserve(operation_id='retry-1'))
        with self.assertRaises(DomainError):self.reserve((2,),operation_id='retry-1')
        self.assertEqual(len(self.fetch('reservations')),1)

    def test_linked_requires_own_registration_and_coverage(self):
        reg=self.cmd('register',{'id':1})['id']
        with self.assertRaises(DomainError):self.reserve(user=self.second,registration_id=reg)
        with self.assertRaises(DomainError):self.reserve(registration_id=reg,end=stamp(now()+timedelta(days=1)))
        self.reserve(registration_id=reg)

    def test_cancel_cascade_preserves_borrowed_and_independent(self):
        reg=self.cmd('register',{'id':1})['id']
        rid=self.reserve((1,2),registration_id=reg)['ids']
        self.reserve((3,))
        with self.database.transaction() as db:db.execute("UPDATE reservations SET status='borrowed' WHERE id=?",(rid[0],))
        self.cmd('cancel_registration',{'id':reg})
        self.assertEqual([r['status'] for r in self.fetch('reservations')],['borrowed','cancelled','reserved'])

    def test_cancellation_rolls_back_if_notification_storage_fails(self):
        reg=self.cmd('register',{'id':1})['id'];self.reserve(registration_id=reg)
        with patch.object(self.model,'notify',side_effect=sqlite3.OperationalError('disk failure')):
            with self.assertRaises(sqlite3.OperationalError):self.cmd('cancel_registration',{'id':reg})
        self.assertEqual(self.fetch('registrations')[0]['status'],'registered')
        self.assertEqual(self.fetch('reservations')[0]['status'],'reserved')

    def test_notification_delivery_failure_retries_without_business_rollback(self):
        reg=self.cmd('register',{'id':1})['id'];self.reserve(registration_id=reg)
        self.cmd('cancel_registration',{'id':reg})
        with patch.object(self.model,'deliver_notification',side_effect=sqlite3.OperationalError('delivery down')):
            with self.assertLogs(level='ERROR'):self.model.tick()
        self.assertEqual(self.fetch('reservations')[0]['status'],'cancelled')
        self.assertEqual(self.fetch('notifications'),[])
        self.model.tick()
        self.assertEqual(self.fetch('notifications'),[])
        with patch('models.platform.now',return_value=now()+timedelta(minutes=1)):
            self.model.tick();self.model.tick()
        self.assertEqual(len(self.fetch('notifications')),len(self.fetch('notification_outbox')))
        self.assertTrue(all(n['delivered'] for n in self.fetch('notification_outbox')))

    def test_notification_moves_to_admin_queue_after_three_retries(self):
        t=now().replace(microsecond=0)
        with self.database.transaction() as db:
            self.model.notify(db,3,'测试消息')
        with patch.object(self.model,'deliver_notification',side_effect=sqlite3.OperationalError('delivery down')):
            for minutes in range(4):
                with patch('models.platform.now',return_value=t+timedelta(minutes=minutes)):
                    with self.assertLogs(level='ERROR'):
                        self.model.deliver_notifications()
        self.model.deliver_notifications()
        queue=self.model.snapshot(self.admin)['failed_notifications']
        self.assertEqual([(n['attempts'],n['failure']) for n in queue],[(4,'OperationalError')])
        self.cmd('retry_notification',{'id':queue[0]['id']},self.admin)
        self.assertEqual(len(self.fetch('notifications')),1)

    def test_evidence_cleanup_waits_for_read_and_retention(self):
        def chunk(kind, value):
            return struct.pack('!I',len(value))+kind+value+struct.pack('!I',zlib.crc32(kind+value))
        png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(bytes(4)))+chunk(b'IEND',b'')
        image=base64.b64encode(png).decode()
        purchase=self.reserve()['ids'][0]
        t=now().replace(microsecond=0)
        with patch('models.platform.now',return_value=t):
            with self.database.transaction() as db:
                db.execute("UPDATE reservations SET status='completed',returned=? WHERE id=?",(stamp(t),purchase))
                violation=self.model.violation(db,3,'overdue',purchase,stamp(t),'proof','effective')
            self.cmd('add_evidence',{'id':purchase,'type':'reservations','images':[image]})
            self.cmd('record_course_review',{'closed':stamp(t),'password':'TrailDemo2026!'},self.admin)
        attachment=self.fetch('evidence_files')[0]['id']
        with self.assertRaises(DomainError):
            self.model.evidence_file(self.second,attachment)
        self.assertEqual(self.model.evidence_file(self.user,attachment)[0],png)
        self.assertEqual(self.model.evidence_file(self.admin,attachment,'admin-evidence')[0],png)
        access = self.fetch('audit')[-1]
        self.assertEqual((access['action'],access['object_type'],access['object_id'],access['request_id']),
                         ('view_evidence','reservations',purchase,'admin-evidence'))
        with patch('models.platform.now',return_value=t+timedelta(days=91)):
            self.assertEqual(self.cmd('cleanup_evidence',{'password':'TrailDemo2026!'},self.admin)['removed'],[])
            self.cmd('violation_detail',{'id':violation})
        with patch('models.platform.now',return_value=t+timedelta(days=188)):
            self.assertEqual(self.cmd('cleanup_evidence',{'password':'TrailDemo2026!'},self.admin)['removed'],[attachment])
        self.assertEqual(len(self.fetch('reservations')),1)
        self.assertEqual(len(self.fetch('violations')),1)

    def test_24_hour_boundary_and_admin_exception(self):
        reg=self.cmd('register',{'id':1})['id']
        t=now().replace(microsecond=0)
        with self.database.transaction() as db:db.execute('UPDATE activities SET start=? WHERE id=1',(stamp(t+timedelta(hours=24)),))
        with patch('models.platform.now',return_value=t):self.cmd('cancel_registration',{'id':reg})
        reg=self.cmd('register',{'id':1})['id']
        with patch('models.platform.now',return_value=t+timedelta(seconds=1)):
            with self.assertRaises(DomainError):self.cmd('cancel_registration',{'id':reg})
            with self.assertRaises(DomainError):self.cmd('cancel_registration',{'id':reg,'reason':'突发情况'},self.leader)
            request=self.cmd('request_cancellation',{'id':reg,'reason':'突发情况'})['id']
        with patch('models.platform.now',return_value=t+timedelta(hours=24,seconds=1)):
            with self.assertRaises(DomainError):self.cmd('review_cancellation',{'id':request,'approve':True,'reason':'突发情况'},self.leader)
            self.cmd('review_cancellation',{'id':request,'approve':True,'reason':'突发情况'},self.admin)
            self.assertEqual(self.fetch('registrations')[-1]['status'],'cancelled')

    def test_maintenance_blocks_new_reservations_and_flags_existing(self):
        self.reserve()
        self.cmd('equipment_state',{'id':1,'status':'maintenance','reason':'检查维修'},self.leader)
        with self.assertRaises(DomainError):self.reserve(user=self.second)
        self.assertTrue(self.fetch('reservations')[0]['risk'])

    def test_new_equipment_requires_current_review_submission(self):
        source=self.fetch('equipment')[0]
        details={name:source[name] for name in ('name','type','description','place','available_from','available_to')}
        key=self.cmd('save_equipment',{'asset':'QA-DRAFT',**details},self.leader)['id']
        with self.assertRaises(DomainError):
            self.cmd('review_equipment',{'id':key,'approve':True,'reason':'review'},self.admin)
        self.cmd('submit_equipment',{'id':key},self.leader)
        old=self.fetch('equipment')[-1]['review_token']
        self.cmd('save_equipment',{'id':key,'asset':'QA-DRAFT',**details,'place':'Updated point'},self.leader)
        self.cmd('submit_equipment',{'id':key},self.leader)
        current=self.fetch('equipment')[-1]['review_token']
        with self.assertRaises(DomainError):
            self.cmd('review_equipment',{'id':key,'review_token':old,'approve':True,'reason':'stale'},self.admin)
        self.cmd('review_equipment',{'id':key,'review_token':current,'approve':True,'reason':'approved'},self.admin)
        self.assertEqual(self.fetch('equipment')[-1]['status'],'active')

    def test_overdue_is_unique_and_blocks_future_delivery(self):
        self.reserve()
        with self.database.transaction() as db:
            db.execute("UPDATE reservations SET status='borrowed',start=?,end=?",(stamp(now()-timedelta(hours=3)),stamp(now()-timedelta(hours=1))))
        self.model.tick();self.model.tick()
        self.assertEqual(len(self.fetch('violations')),1)
        with self.assertRaises(DomainError):self.reserve(user=self.second)

    def test_handover_and_return_are_idempotent(self):
        rid=self.reserve()['ids'][0]
        with self.database.transaction() as db:db.execute('UPDATE reservations SET start=?,end=? WHERE id=?',(stamp(now()-timedelta(minutes=1)),stamp(now()+timedelta(hours=3)),rid))
        self.cmd('borrow',{'id':rid,'note':'本人及实物已核验'},self.leader)
        self.cmd('borrow',{'id':rid,'note':'重试'},self.leader)
        self.cmd('return',{'id':rid,'note':'完好','condition':'good'},self.leader)
        self.cmd('return',{'id':rid,'note':'重试','condition':'good'},self.leader)
        audits=[a for a in self.fetch('audit') if a['action'] in ('borrow','return')]
        self.assertEqual(len(audits),2)
        self.assertEqual(self.fetch('reservations')[0]['status'],'completed')

    def test_timeout_and_activity_clock_are_idempotent(self):
        rid=self.reserve()['ids'][0]
        with self.database.transaction() as db:
            db.execute('UPDATE reservations SET start=?,end=? WHERE id=?',(stamp(now()-timedelta(hours=3)),stamp(now()+timedelta(hours=1)),rid))
            db.execute('UPDATE activities SET start=?,end=? WHERE id=1',(stamp(now()-timedelta(hours=3)),stamp(now()-timedelta(hours=1))))
        self.model.tick();self.model.tick()
        self.assertEqual(self.fetch('reservations')[0]['status'],'cancelled')
        self.assertEqual(self.fetch('activities')[0]['status'],'ended')
        self.assertEqual(len(self.fetch('notifications')),1)
        self.assertEqual(len(self.fetch('violations')),0)

    def test_restriction_appeal_and_no_old_retrigger(self):
        with self.database.transaction() as db:
            for i in range(3):self.model.violation(db,3,'overdue',100+i,stamp(),'证据','effective')
        with self.assertRaises(DomainError):self.cmd('register',{'id':1})
        self.cmd('violation_detail',{'id':1})
        appeal=self.cmd('appeal',{'id':1,'reason':'归还记录有误'})['id']
        self.cmd('review_appeal',{'id':appeal,'approve':True,'reason':'证据核实','password':'TrailDemo2026!'},self.admin)
        self.cmd('register',{'id':1})
        with self.database.transaction() as db:self.model.restrict(db,3)
        self.assertEqual(len(self.fetch('restrictions')),1)
        self.assertTrue(self.fetch('restrictions')[0]['revoked'])

    def test_restriction_expires_without_retriggering_old_records(self):
        t=now()
        with self.database.transaction() as db:
            for i in range(3):self.model.violation(db,3,'overdue',100+i,stamp(),'证据','effective')
        with patch('models.platform.now',return_value=t+timedelta(days=31)):
            with self.database.transaction() as db:
                self.model.restrict(db,3);self.model.eligible(db,self.user)
        self.assertEqual(len(self.fetch('restrictions')),1)

    def test_statistics_count_cancelled_registration_and_first_publish(self):
        reg=self.cmd('register',{'id':1})['id'];self.cmd('register',{'id':1});self.cmd('cancel_registration',{'id':reg})
        values=self.model.statistics(self.admin,stamp(now()-timedelta(days=1)),stamp(now()+timedelta(days=1)))
        self.assertEqual(values['成功报名人次'],1)
        self.assertEqual(values['其中已取消报名'],1)
        self.assertEqual(values['首次发布活动'],3)

    def test_demotion_requires_transfer_and_sensitive_reauth(self):
        with self.assertRaises(DomainError):self.cmd('manage_user',{'id':2,'role':'user','password':'wrong'},self.admin)
        with self.assertRaises(DomainError):self.cmd('manage_user',{'id':2,'role':'user','password':'TrailDemo2026!'},self.admin)
        self.cmd('manage_user',{'id':4,'role':'leader','password':'TrailDemo2026!'},self.admin)
        transfer=self.cmd('transfer',{'type':'equipment','id':1,'owner_id':4,'reason':'轮换','password':'TrailDemo2026!'},self.admin)['id']
        self.assertEqual(self.fetch('equipment')[0]['owner_id'],2)
        self.cmd('confirm_transfer',{'id':transfer},self.second)
        self.cmd('approve_transfer',{'id':transfer,'password':'TrailDemo2026!'},self.admin)
        self.assertEqual(self.fetch('equipment')[0]['owner_id'],4)

    def test_password_reset_invalidates_session(self):
        login=self.model.login({'account':self.user['account'],'password':'TrailDemo2026!'})
        account={'account':self.user['account']}
        code=self.model.issue_code(account,'unit-test',True,'reset')
        form={**account,'challenge':code['challenge'],'code':code['demo_code'],'password':'AnotherStrong123!'}
        self.model.reset(form)
        with self.assertRaises(DomainError):self.model.authenticate(login['token'])
        with self.assertRaises(DomainError):self.model.reset(form)


class HTTPTests(unittest.TestCase):
    setUp = PlatformTests.setUp
    tearDown = PlatformTests.tearDown
    def test_http_auth_csrf_escaping_and_logout(self):
        server=Server(('127.0.0.1',0),self.model,True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port)
        opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def post(path,data,header=True):
            headers={'Content-Type':'application/json'}
            if header:headers['X-Requested-With']='TrailTogether'
            return opener.open(urllib.request.Request(base+path,data=json.dumps(data).encode(),headers=headers))
        try:
            with self.assertRaises(urllib.error.HTTPError) as caught:opener.open(base+'/api/state')
            self.assertEqual(caught.exception.code,401)
            with self.assertRaises(urllib.error.HTTPError) as caught:post('/api/login',{'account':'user@example.test','password':'TrailDemo2026!'},False)
            self.assertEqual(caught.exception.code,403)
            response=post('/api/login',{'account':'user@example.test','password':'TrailDemo2026!'})
            self.assertIn('HttpOnly',response.headers['Set-Cookie'])
            payload=json.load(opener.open(base+'/api/state'))
            self.assertEqual(payload['data']['user']['role'],'user')
            self.assertNotIn('password',payload['data']['user'])
            response=opener.open(base+'/')
            self.assertIn("script-src 'self'",response.headers['Content-Security-Policy'])
            post('/api/logout',{})
            with self.assertRaises(urllib.error.HTTPError):opener.open(base+'/api/state')
        finally:
            server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
