import json
import sqlite3
import unittest
from datetime import timedelta
from unittest.mock import patch

import test_platform
from models.platform import DomainError, now, row, stamp
from models.database import Database


class SRSDraftBoundaries(unittest.TestCase):
    setUp = test_platform.PlatformTests.setUp
    tearDown = test_platform.PlatformTests.tearDown
    cmd = test_platform.PlatformTests.cmd
    reserve = test_platform.PlatformTests.reserve
    fetch = test_platform.PlatformTests.fetch

    def test_activity_actions_use_registration_history_and_server_clock(self):
        activity = self.activity['id']
        details = lambda: next(a for a in self.model.snapshot(self.leader)['activities'] if a['id']==activity)
        self.assertTrue(details()['can_unpublish'])
        self.assertTrue(self.model.activity_detail(self.leader,activity)['can_unpublish'])
        registration = self.cmd('register',{'id':activity})['id']
        self.cmd('cancel_registration',{'id':registration})
        self.assertEqual(details()['enrolled'],0)
        self.assertFalse(details()['can_unpublish'])
        self.assertFalse(self.model.activity_detail(self.leader,activity)['can_unpublish'])
        with self.assertRaises(DomainError):
            self.cmd('unpublish_activity',{'id':activity},self.leader)

        start = now().replace(microsecond=0)
        end = start+timedelta(hours=1)
        registration = self.cmd('register',{'id':activity})['id']
        with self.database.transaction() as db:
            db.execute('UPDATE activities SET start=?,end=? WHERE id=?',(stamp(start),stamp(end),activity))
        with patch('models.platform.now',return_value=start):
            self.cmd('checkin',{'id':registration,'reason':'Checked attendee in person'},self.leader)
        with patch('models.platform.now',return_value=end):
            self.cmd('checkin',{'id':registration,'reason':'Corrected using the signed attendance sheet','status':'registered'},self.leader)
        audit = json.loads(self.fetch('audit')[-1]['summary'])
        self.assertEqual(audit['before']['checkin'],stamp(start))
        self.assertIsNone(audit['after']['checkin'])
        self.assertEqual(audit['evidence'],'Corrected using the signed attendance sheet')

    def test_activity_uses_start_as_default_deadline_and_checks_safety_on_submit(self):
        fields = ('title','description','route','place','start','end','difficulty','capacity','safety')
        activity = self.cmd('save_activity',{field:self.activity[field] for field in fields},self.leader)['id']
        with self.database.transaction() as db:
            self.assertEqual(row(db,'activities',activity)['deadline'],self.activity['start'])
            db.execute("UPDATE activities SET safety='' WHERE id=?",(activity,))
        with self.assertRaisesRegex(DomainError,'缺少活动字段：safety'):
            self.cmd('submit_activity',{'id':activity},self.leader)
        self.assertEqual(self.fetch('activities')[-1]['status'],'draft')

    def test_admin_cannot_decide_own_cancellation_violation_or_appeal(self):
        current = now().replace(microsecond=0)
        activity = self.activity['id']
        password = 'TrailDemo2026!'
        with self.database.transaction() as db:
            db.execute('UPDATE activities SET start=?,deadline=? WHERE id=?',
                       (stamp(current+timedelta(hours=12)),stamp(current+timedelta(hours=10)),activity))
        registration = self.cmd('register',{'id':activity},self.admin)['id']
        cancellation = self.cmd('request_cancellation',{'id':registration,'reason':'Unavailable'},self.admin)['id']
        booking = self.reserve(user=self.admin)['ids'][0]
        with self.database.transaction() as db:
            violation = self.model.violation(db,1,'overdue',booking,stamp(current),'Evidence','effective')
            damage = self.model.violation(db,1,'damage',booking,stamp(current),'Evidence','pending')
        self.cmd('violation_detail',{'id':violation},self.admin)
        appeal = self.cmd('appeal',{'id':violation,'reason':'Review receipt'},self.admin)['id']
        for action,key in [('review_cancellation',cancellation),('review_violation',damage),('review_appeal',appeal)]:
            with self.subTest(action=action), self.assertRaises(DomainError) as denied:
                self.cmd(action,{'id':key,'approve':True,'reason':'Accepted','password':password},self.admin)
            self.assertEqual(denied.exception.status,403)
        self.assertEqual(self.fetch('cancellation_requests')[0]['status'],'pending')
        self.assertEqual(self.fetch('appeals')[0]['status'],'pending')

    def test_binding_does_not_mark_unverified_primary_as_verified(self):
        sent = {}
        self.model.send_code = lambda account, code: sent.update({account:code})
        admin_email, backup = 'new-admin@example.test', 'verified-backup@example.test'
        password = 'TrailDemo2026!'
        created = self.cmd('create_admin',{'account':admin_email,'name':'New administrator',
                                          'new_password':password,'password':password},self.admin)['id']
        with self.database.read() as db:
            account = row(db,'users',created)
        challenge = self.model.issue_code({'account':backup,'password':password},'test',False,'contact',account)
        self.model.update_contact(account,{'account':backup,'password':password,'code':sent[backup],**challenge},'bind-backup')
        with self.assertRaises(DomainError) as denied:
            self.model.issue_code({'account':admin_email},'test',False,'reset')
        self.assertEqual(denied.exception.code,'UNAVAILABLE')
        with patch('models.platform.now',return_value=now()+timedelta(minutes=1)):
            self.model.issue_code({'account':backup},'test',False,'reset')
        self.assertEqual(set(sent),{backup})

    def test_reservation_events_share_one_operation_and_preserve_rejections(self):
        values = {'equipment_ids':[1], 'start':self.activity['start'],'end':self.activity['end'],
                  'operation_id':'srs-booking'}
        first = self.model.command(self.user,'reserve',values,'first-reservation-request')
        self.assertEqual(self.cmd('reserve',values),first)
        events = self.fetch('reservation_events')
        self.assertEqual([(r['action'],r['request_id'],r['reservation_id']) for r in events],
                         [('submit','first-reservation-request',0),('success','first-reservation-request',first['ids'][0])])
        with self.database.transaction() as db:
            db.execute('UPDATE users SET active=0 WHERE id=?',(self.user['id'],))
        for request in ('first-disabled-request','retry-disabled-request'):
            with self.assertRaises(DomainError):
                self.model.command(self.user,'reserve',{**values,'operation_id':'srs-disabled'},request)
        result = self.model.operation(self.user,'srs-disabled')
        self.assertEqual(result['error'][0],'FORBIDDEN')
        self.assertEqual([(r['action'],r['request_id']) for r in self.fetch('reservation_events')[2:]],
                         [('submit','first-disabled-request')])

    def test_scheduler_failure_records_object_and_recovery(self):
        current = now().replace(microsecond=0)
        booking = self.reserve()['ids'][0]
        with self.database.transaction() as db:
            db.execute('UPDATE reservations SET start=?,end=? WHERE id=?',
                       (stamp(current-timedelta(hours=3)),stamp(current+timedelta(hours=1)),booking))
        with patch.object(self.model,'notify',side_effect=sqlite3.OperationalError('temporary storage failure')):
            with self.assertLogs(level='ERROR'):
                self.assertFalse(self.model.run_scheduler())
        failed = self.model.snapshot(self.admin)['scheduled_failures'][0]
        self.assertEqual((failed['object_type'],failed['object_id'],failed['reason']),('reservations',booking,'OperationalError'))
        self.assertEqual(self.fetch('reservations')[0]['status'],'reserved')
        self.assertTrue(self.cmd('retry_task',{},self.admin)['success'])
        self.assertEqual(self.model.snapshot(self.admin)['scheduled_failures'],[])
        self.assertEqual(self.fetch('reservations')[0]['status'],'cancelled')
        self.assertTrue(any(audit['request_id']==failed['request_id'] and audit['result']=='failure' for audit in self.fetch('audit')))

    def test_approval_and_revoked_violation_notices_survive_bulk_read(self):
        self.cmd('change_capacity',{'id':1,'capacity':10},self.leader)
        proposal = self.fetch('capacity_requests')[0]
        self.cmd('review_capacity',{'id':proposal['id'],'approve':True,'reason':'Reviewed'},self.admin)
        with self.database.transaction() as db:
            db.execute("INSERT INTO notifications(user_id,message,created,message_key) VALUES(2,?,?,'legacy.text')",
                       ('违规 #1 已撤销：核实按时交回',stamp()))
        Database(self.database.path)
        self.model.deliver_notifications()
        self.cmd('read_other_notifications',{},self.leader)
        state = self.model.snapshot(self.leader)
        self.assertEqual({n['message_key'] for n in state['notifications'] if n['important'] and not n['read']},
                         {'capacity.reviewed','violation.revoked'})

    def test_early_return_correction_revokes_penalty_and_closes_appeal(self):
        later = self.reserve()['ids'][0]
        future = self.reserve((1,), user=self.second, start=stamp(now()+timedelta(days=5)), end=stamp(now()+timedelta(days=5,hours=3)))['ids'][0]
        current = now().replace(microsecond=0)
        due = current-timedelta(minutes=20)
        with self.database.transaction() as db:
            db.execute("UPDATE reservations SET status='borrowed',start=?,end=?,borrowed=? WHERE id=?",
                       (stamp(due-timedelta(hours=2)),stamp(due),stamp(due-timedelta(hours=2)),later))
            for key in (100,101):
                self.model.violation(db,3,'overdue',key,stamp(due-timedelta(days=1)),'evidence','effective')
        with patch('models.platform.now',return_value=current):
            self.model.tick()
            violation = next(v for v in self.fetch('violations') if v['object_id']==later)
            self.cmd('violation_detail',{'id':violation['id']})
            appeal=self.cmd('appeal',{'id':violation['id'],'reason':'returned before deadline'})['id']
            self.cmd('receive_return',{'id':later,'received':stamp(due-timedelta(minutes=5))},self.leader)
            self.model.tick()
            with self.assertRaises(DomainError):
                self.reserve(user=self.second,start=stamp(current+timedelta(days=6)),end=stamp(current+timedelta(days=6,hours=1)))
            booking=next(r for r in self.fetch('reservations') if r['id']==later)
            self.assertEqual((booking['status'],booking['received'],booking['returned']),('borrowed',stamp(due-timedelta(minutes=5)),None))
            self.assertTrue(next(r for r in self.fetch('reservations') if r['id']==future)['risk'])
            self.cmd('return',{'id':later,'condition':'good','note':'inspection complete'},self.leader)
        violation=next(v for v in self.fetch('violations') if v['id']==violation['id'])
        self.assertEqual((violation['status'],violation['used']),('revoked',1))
        self.assertEqual(self.fetch('appeals')[0]['id'],appeal)
        self.assertEqual(self.fetch('appeals')[0]['status'],'closed')
        self.assertEqual([r['revoked'] for r in self.fetch('restrictions')],[1])
        self.assertIsNone(next(r for r in self.fetch('reservations') if r['id']==future)['risk'])

    def test_credit_restriction_preserves_pickup_and_rolls_forward_at_expiry(self):
        booking=self.reserve()['ids'][0]
        start=now().replace(microsecond=0)
        with patch('models.platform.now',return_value=start):
            with self.database.transaction() as db:
                db.execute('UPDATE reservations SET start=? WHERE id=?',(stamp(start),booking))
                self.model.violation(db,3,'overdue',99,stamp(start-timedelta(days=30)),'edge','effective')
                for key in (100,101,102):
                    self.model.violation(db,3,'overdue',key,stamp(start),'initial','effective')
            self.cmd('borrow',{'id':booking,'note':'verified at pickup'},self.leader)
            with self.assertRaises(DomainError):
                self.cmd('register',{'id':1})
        with patch('models.platform.now',return_value=start+timedelta(days=1)):
            with self.database.transaction() as db:
                for key in (103,104,105,106):
                    self.model.violation(db,3,'overdue',key,stamp(),'excess','effective')
        with patch('models.platform.now',return_value=start+timedelta(days=30)):
            with self.assertRaisesRegex(DomainError,'信用受限'):
                self.cmd('register',{'id':1})
        first,second=self.fetch('restrictions')
        violations={v['id']:v for v in self.fetch('violations')}
        self.assertEqual([violations[key]['object_id'] for key in json.loads(first['basis'])],[100,101,102])
        self.assertEqual([violations[key]['object_id'] for key in json.loads(second['basis'])],[103,104,105])
        self.assertEqual(next(v for v in violations.values() if v['object_id']==106)['used'],0)

    def test_transfer_requires_reconfirmation_and_is_atomic(self):
        password='TrailDemo2026!'
        self.cmd('manage_user',{'id':4,'role':'leader','password':password},self.admin)
        key=self.cmd('transfer',{'source_id':2,'owner_id':4,'reason':'rotation','password':password},self.admin)['id']
        self.cmd('confirm_transfer',{'id':key},self.second)
        with self.database.transaction() as db:
            db.execute("INSERT INTO equipment(owner_id,asset,status) VALUES(2,'EXTRA-ASSET','draft')")
        self.cmd('approve_transfer',{'id':key,'password':password},self.admin)
        self.assertEqual(self.fetch('transfers')[0]['status'],'pending')
        self.assertEqual({e['owner_id'] for e in self.fetch('equipment')},{2})
        self.cmd('confirm_transfer',{'id':key},self.second)
        self.cmd('approve_transfer',{'id':key,'password':password},self.admin)
        self.assertEqual({e['owner_id'] for e in self.fetch('equipment')},{4})
        self.assertEqual({a['owner_id'] for a in self.fetch('activities')},{4})

    def test_revision_does_not_replace_old_terms_or_clear_lock(self):
        booked=self.reserve()['ids'][0]
        with self.database.read() as db:
            equipment=row(db,'equipment',1)
        details={k:equipment[k] for k in ('asset','name','type','description','place','available_from','available_to')}
        self.cmd('save_equipment',{'id':1,**details,'place':'New point'},self.leader)
        self.cmd('submit_equipment',{'id':1},self.leader)
        old=self.fetch('equipment_revisions')[0]['id']
        self.cmd('save_equipment',{'id':1,**details,'place':'Final point'},self.leader)
        self.cmd('submit_equipment',{'id':1},self.leader)
        new=self.fetch('equipment_revisions')[-1]['id']
        with self.assertRaises(DomainError):
            self.cmd('review_equipment',{'id':1,'revision_id':old,'reason':'obsolete','approve':True},self.admin)
        self.cmd('lock_equipment',{'id':1,'locked':True,'reason':'inspect'},self.admin)
        self.cmd('review_equipment',{'id':1,'revision_id':new,'reason':'approved','approve':True},self.admin)
        self.assertEqual(self.fetch('equipment')[0]['place'],'Final point')
        self.assertEqual(self.fetch('equipment')[0]['locked'],1)
        booking=next(item for item in self.fetch('reservations') if item['id']==booked)
        self.assertEqual(json.loads(booking['terms'])['place'],details['place'])

    def test_cross_night_service_hours_and_closing_boundary(self):
        with self.database.transaction() as db:
            db.execute("UPDATE equipment SET opens='09:00',closes='18:00' WHERE id=1")
        day=(now()+timedelta(days=4)).date()
        next_day=day+timedelta(days=1)
        booked=self.reserve(start=f'{day}T09:00:00+08:00',end=f'{next_day}T09:00:00+08:00')
        self.assertTrue(booked['ids'])
        with self.assertRaises(DomainError) as caught:
            self.reserve(start=f'{next_day}T10:00:00+08:00',end=f'{next_day}T18:00:00+08:00')
        self.assertEqual(caught.exception.code,'SERVICE_WINDOW')

    def test_capacity_rechecks_current_registrations_when_reviewed(self):
        with self.database.transaction() as db:
            db.execute('UPDATE activities SET capacity=2 WHERE id=1')
        self.cmd('register',{'id':1})
        self.cmd('change_capacity',{'id':1,'capacity':1},self.leader)
        key=self.fetch('capacity_requests')[0]['id']
        self.cmd('register',{'id':1},self.second)
        with self.assertRaises(DomainError):
            self.cmd('review_capacity',{'id':key,'approve':True,'reason':'reduce'},self.admin)
        self.assertEqual(self.fetch('activities')[0]['capacity'],2)

    def test_operation_retry_and_result_are_scoped(self):
        data={'id':1,'operation_id':'register-once'}
        result=self.cmd('register',data)
        self.assertEqual(self.model.operation(self.user,'register-once'),result)
        self.assertEqual(self.cmd('register',data),result)
        self.assertEqual(len(self.fetch('registrations')),1)
        with self.assertRaises(DomainError):
            self.model.operation(self.second,'register-once')
        with self.assertRaises(DomainError):
            self.cmd('register',{'id':2,'operation_id':'register-once'})

    def test_registration_requires_one_time_verified_contact(self):
        address={'account':'verified@example.test'}
        form={**address,'name':'Verified user','password':'InitialPassword!234'}
        with self.assertRaises(DomainError):
            self.model.signup(form)
        challenge=self.model.issue_code(address,'unit-test',True,'signup')
        self.model.signup({**form,'challenge':challenge['challenge'],'code':challenge['demo_code']})
        with self.assertRaises(DomainError):
            self.model.signup({**form,'challenge':challenge['challenge'],'code':challenge['demo_code']})
        self.assertEqual(self.model.login(form)['name'],'Verified user')

    def test_consented_replacement_rechecks_schedule(self):
        booking=self.reserve()['ids'][0]
        self.cmd('lock_equipment',{'id':1,'locked':True,'reason':'inspection'},self.admin)
        proposal=self.cmd('propose_replacement',{'id':booking,'equipment_id':2},self.admin)['id']
        with self.assertRaises(DomainError):
            self.cmd('apply_replacement',{'id':proposal},self.admin)
        self.cmd('accept_replacement',{'id':proposal,'approve':True})
        occupying=self.reserve((2,),user=self.second)['ids'][0]
        with self.assertRaises(DomainError):
            self.cmd('apply_replacement',{'id':proposal},self.admin)
        self.assertEqual(self.fetch('reservations')[0]['equipment_id'],1)
        self.cmd('cancel_reservation',{'id':occupying},self.second)
        self.cmd('apply_replacement',{'id':proposal},self.admin)
        self.assertEqual(self.fetch('reservations')[0]['equipment_id'],2)

    def test_disabled_account_sees_personal_history_and_can_cancel(self):
        registration=self.cmd('register',{'id':1})['id']
        with self.database.transaction() as db:
            db.execute('UPDATE users SET active=0 WHERE id=3')
        state=self.model.snapshot(self.user)
        self.assertEqual([a['id'] for a in state['activities']],[1])
        self.assertEqual(state['equipment'],[])
        with self.assertRaises(DomainError):
            self.model.activity_detail(self.user,2)
        self.cmd('cancel_registration',{'id':registration})
        self.assertEqual(self.fetch('registrations')[0]['status'],'cancelled')

    def test_database_reopen_preserves_old_completed_loans(self):
        returned=stamp(now()-timedelta(days=3))
        with self.database.transaction() as db:
            key=db.execute("INSERT INTO reservations(user_id,equipment_id,status,returned) VALUES(3,1,'completed',?)",(returned,)).lastrowid
        Database(self.database.path)
        Database(self.database.path)
        with self.database.read() as db:
            booking=row(db,'reservations',key)
            self.assertEqual((booking['status'],booking['received'],booking['returned']),('completed',returned,returned))
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
