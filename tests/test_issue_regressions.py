"""Regression evidence for acceptance issues, using real transactions."""
import test_platform as fixtures
import unittest
from models.platform import DomainError, row, stamp, now
from datetime import timedelta


class IssueRegressions(unittest.TestCase):
    setUp=fixtures.PlatformTests.setUp
    tearDown=fixtures.PlatformTests.tearDown
    cmd=fixtures.PlatformTests.cmd
    reserve=fixtures.PlatformTests.reserve
    fetch=fixtures.PlatformTests.fetch
    def test_snapshot_pagination_and_permissions(self):
        for i in range(3):
            self.reserve((i+1,))
        first=self.model.snapshot(self.user,{'limit':'2'})
        second=self.model.snapshot(self.user,{'limit':'2','reservations_offset':'2'})
        self.assertEqual(len(first['reservations']),2)
        self.assertTrue(first['pagination']['reservations']['has_more'])
        self.assertEqual(len(second['reservations']),1)
        self.assertFalse(second['pagination']['reservations']['has_more'])
        self.assertFalse(set(r['id'] for r in first['reservations']) & set(r['id'] for r in second['reservations']))
        self.assertEqual(self.model.snapshot(self.second,{'limit':'2'})['reservations'],[])

    def test_checkin_boundaries_and_absence_conflict(self):
        registration=self.cmd('register',{'id':1})['id']
        start=stamp(now()-timedelta(hours=2))
        with self.database.transaction() as db:
            db.execute("UPDATE activities SET status='ended',start=?,end=? WHERE id=1",(start,stamp(now()-timedelta(hours=1))))
        with self.assertRaises(DomainError):self.cmd('checkin',{'id':registration,'reason':'wrong leader'},self.second)
        with self.assertRaises(DomainError):self.cmd('checkin',{'id':registration,'reason':'future','checkin':stamp(now()+timedelta(hours=1))},self.leader)
        self.cmd('report_absence',{'id':registration,'evidence':'leader evidence'},self.leader)
        self.assertEqual(self.fetch('violations')[0]['status'],'pending')
        with self.assertRaises(DomainError):self.cmd('checkin',{'id':registration,'reason':'contradicting evidence'},self.leader)

    def test_system_audit_objects_and_no_repeated_overdue_audit(self):
        reservation=self.reserve()['ids'][0]
        with self.database.transaction() as db:db.execute("UPDATE reservations SET status='borrowed',end=? WHERE id=?",(stamp(now()-timedelta(hours=1)),reservation))
        self.model.tick();self.model.tick()
        audits=[a for a in self.fetch('audit') if a['action']=='loan_overdue']
        self.assertEqual(len(audits),1)
        self.assertEqual(audits[0]['role'],'system')
        self.assertEqual(audits[0]['object_id'],reservation)
        self.assertTrue(audits[0]['request_id'].startswith('scheduler-'))
    def test_contact_scope_and_audit(self):
        registration=self.cmd('register',{'id':1})['id']
        with self.assertRaises(DomainError):self.model.contact(self.second,registration,'event contact','test')
        result=self.model.contact(self.leader,registration,'event contact','test')
        self.assertEqual(result['account'],self.user['account'])
        self.assertEqual(self.fetch('audit')[-1]['action'],'view_contact')
        self.cmd('cancel_registration',{'id':registration})
        with self.assertRaises(DomainError):self.model.contact(self.leader,registration,'event contact','test')

    def test_admin_bootstrap_is_one_time(self):
        with self.assertRaises(DomainError):self.model.initialize_admin('new@example.test','Admin','SecurePassword!')

    def test_contact_equipment_scope_and_admin_trace(self):
        reservation=self.reserve()['ids'][0]
        result=self.model.contact(self.leader,None,'pickup coordination','pickup',reservation)
        self.assertEqual(result['account'],self.user['account'])
        self.model.contact(self.admin,None,'resolve delivery risk','admin-contact',reservation)
        with self.assertRaises(DomainError):self.model.contact(self.second,None,'unauthorized query','denied',reservation)
        self.assertEqual(self.fetch('audit')[-1]['request_id'],'admin-contact')

    def test_restricted_borrower_can_return_and_risk_is_cleared(self):
        rid=self.reserve()['ids'][0]
        with self.database.transaction() as db:
            db.execute("UPDATE reservations SET status='borrowed',end=? WHERE id=?",(stamp(now()-timedelta(hours=1)),rid))
            db.execute("INSERT INTO restrictions(user_id,start,end,basis) VALUES(?,?,?,'[]')",(3,stamp(now()-timedelta(days=1)),stamp(now()+timedelta(days=1))))
        self.model.tick()
        self.cmd('return',{'id':rid,'condition':'good','note':'accepted despite restriction'},self.leader)
        self.assertEqual(self.fetch('reservations')[0]['status'],'completed')

    def test_beijing_week_month_half_open_statistics(self):
        # Monday midnight in Beijing is Sunday 16:00 UTC; February ends at Mar 1.
        with self.database.transaction() as db:
            for created in ('2026-02-01T15:59:59+00:00','2026-02-01T16:00:00+00:00','2026-02-08T15:59:59+00:00','2026-02-08T16:00:00+00:00','2026-02-28T15:59:59+00:00','2026-02-28T16:00:00+00:00'):
                db.execute("INSERT INTO registrations(user_id,activity_id,status,created) VALUES(3,1,'cancelled',?)",(created,))
        weekly=self.model.statistics(self.admin,'2026-02-02T00:00:00+08:00','2026-02-09T00:00:00+08:00')
        monthly=self.model.statistics(self.admin,'2026-02-01T00:00:00+08:00','2026-03-01T00:00:00+08:00')
        self.assertEqual(weekly['成功报名人次'],2)
        self.assertEqual(monthly['成功报名人次'],5)

    def test_retired_outstanding_responsibility_survives_demotion(self):
        rid=self.reserve()['ids'][0]
        with self.database.transaction() as db:
            db.execute("UPDATE activities SET status='ended'")
            db.execute("UPDATE equipment SET status='retired'")
            db.execute("UPDATE reservations SET status='borrowed' WHERE id=?",(rid,))
        with self.assertRaises(DomainError):
            self.cmd('manage_user',{'id':2,'role':'user','password':'TrailDemo2026!'},self.admin)
        self.cmd('manage_user',{'id':4,'role':'leader','password':'TrailDemo2026!'},self.admin)
        transfer=self.cmd('transfer',{'source_id':2,'owner_id':4,'reason':'轮换','password':'TrailDemo2026!'},self.admin)['id']
        self.cmd('confirm_transfer',{'id':transfer},self.second)
        self.cmd('approve_transfer',{'id':transfer,'password':'TrailDemo2026!'},self.admin)
        self.cmd('manage_user',{'id':2,'role':'user','password':'TrailDemo2026!'},self.admin)
        with self.database.transaction() as db:
            db.execute('UPDATE users SET active=0 WHERE id=3')
            custodian=row(db,'users',4)
        self.cmd('return',{'id':rid,'condition':'good','note':'disabled borrower return'},custodian)
        self.assertEqual(self.fetch('reservations')[0]['status'],'completed')

    def test_disabled_admin_live_permissions(self):
        with self.database.transaction() as db: db.execute('UPDATE users SET active=0 WHERE id=1')
        self.assertNotIn('users',self.model.snapshot(self.admin))
        for call in (lambda:self.model.audits(self.admin,{}),lambda:self.model.statistics(self.admin,stamp(now()),stamp(now()+timedelta(days=1)))):
            with self.assertRaises(DomainError):call()

    def test_activity_leader_sees_readiness_only(self):
        reg=self.cmd('register',{'id':1})['id']
        self.reserve(registration_id=reg)
        with self.database.transaction() as db:
            db.execute("UPDATE users SET role='leader' WHERE id=4")
            db.execute("UPDATE equipment SET owner_id=4 WHERE id=1")
            db.execute("UPDATE reservations SET note='private handover',condition='damaged'")
        record=self.model.snapshot(self.leader)['reservations'][0]
        self.assertNotIn('note',record)
        self.assertNotIn('condition',record)
        self.assertNotIn('user_id',record)
        self.assertEqual(record['status'],'reserved')

    def test_roster_mask_and_export_audit(self):
        self.cmd('register',{'id':1})
        roster=self.model.roster(self.leader,1,'export-test')
        self.assertEqual(roster[0][1],'us***@example.test')
        self.assertEqual(self.fetch('audit')[-1]['action'],'export_roster')
        with self.database.transaction() as db:db.execute('UPDATE users SET active=0 WHERE id=2')
        with self.assertRaises(DomainError):self.model.roster(self.leader,1,'disabled')

    def test_availability_matches_half_open_and_unscheduled_overdue(self):
        self.reserve()
        query={'start':self.activity['start'],'end':self.activity['end']}
        self.assertNotIn(1,[e['id'] for e in self.model.availability(self.user,query)])
        query={'start':self.activity['end'],'end':stamp(now()+timedelta(days=4))}
        self.assertIn(1,[e['id'] for e in self.model.availability(self.user,query)])
        with self.database.transaction() as db:db.execute("UPDATE reservations SET status='borrowed',end=?",(stamp(now()-timedelta(hours=1)),))
        self.assertNotIn(1,[e['id'] for e in self.model.availability(self.user,query)])
        with self.assertRaises(DomainError):self.reserve(user=self.second,**query)

    def test_checkin_revoke_and_correct_audit(self):
        reg=self.cmd('register',{'id':1})['id']
        start=stamp(now()-timedelta(hours=1))
        with self.database.transaction() as db:db.execute("UPDATE activities SET status='running',start=? WHERE id=1",(start,))
        self.cmd('checkin',{'id':reg,'reason':'verified','checkin':start},self.leader)
        self.cmd('checkin',{'id':reg,'reason':'mistaken identity','status':'registered'},self.leader)
        self.assertIsNone(self.fetch('registrations')[0]['checkin'])
        self.assertIn('before',self.fetch('audit')[-1]['summary'])

    def test_risk_clears_after_repair(self):
        self.reserve()
        self.cmd('equipment_state',{'id':1,'status':'maintenance','reason':'repair'},self.leader)
        self.cmd('equipment_state',{'id':1,'status':'active','reason':'repaired'},self.leader)
        self.assertIsNone(self.fetch('reservations')[0]['risk'])
