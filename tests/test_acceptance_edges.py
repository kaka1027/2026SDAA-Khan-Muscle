import unittest
from datetime import timedelta
from unittest.mock import patch
import test_platform as fixtures
from models.platform import DomainError, now, stamp
from models.database import Database


class AcceptanceEdges(unittest.TestCase):
    setUp=fixtures.PlatformTests.setUp
    tearDown=fixtures.PlatformTests.tearDown
    cmd=fixtures.PlatformTests.cmd
    reserve=fixtures.PlatformTests.reserve
    fetch=fixtures.PlatformTests.fetch
    def test_availability_type_service_window_and_states(self):
        query={'start':self.activity['start'],'end':self.activity['end'],'type':'登山杖'}
        self.assertEqual({e['id'] for e in self.model.availability(self.user,query)},{1,4})
        with self.database.transaction() as db:
            db.execute("UPDATE equipment SET status='maintenance' WHERE id=1")
            db.execute('UPDATE equipment SET available_to=? WHERE id=4',(self.activity['start'],))
        self.assertEqual(self.model.availability(self.user,query),[])

    def test_notification_stable_payload_retry_preserves_reason(self):
        reg=self.cmd('register',{'id':1})['id']
        self.cmd('cancel_registration',{'id':reg,'reason':'Custom text 原文'})
        outbox=self.fetch('notification_outbox')[0]
        self.assertEqual(outbox['message_key'],'registration.cancelled')
        self.model.tick();self.model.tick()
        inbox=self.fetch('notifications')[0]
        self.assertEqual(inbox['message_key'],outbox['message_key'])
        self.assertEqual(inbox['message_params'],outbox['message_params'])
        self.assertIn('Custom text 原文',inbox['message_params'])
        self.assertEqual(len(self.fetch('notifications')),1)

    def test_legacy_notification_migration_is_idempotent(self):
        with self.database.transaction() as db:
            db.execute("INSERT INTO notifications(user_id,message,created) VALUES(3,'预约 #42 已取消',?)",(stamp(),))
        Database(self.database.path);Database(self.database.path)
        record=self.fetch('notifications')[0]
        self.assertEqual(record['message_key'],'booking.cancelled')
        self.assertEqual(record['message_params'],'{"id": "42"}')
        self.assertEqual(record['read'],0)

    def test_momentum_metrics_are_accurate_beyond_first_page(self):
        with self.database.transaction() as db:
            for i in range(60):
                activity=db.execute("INSERT INTO activities(owner_id,title,start,end,deadline,status,capacity,created,first_published) VALUES(2,?,?,?,?, 'published',10,?,?)",(f'Extra {i}',self.activity['start'],self.activity['end'],self.activity['deadline'],stamp(),stamp())).lastrowid
                equipment=db.execute("INSERT INTO equipment(owner_id,asset,name,type,place,available_from,available_to,status) VALUES(2,?,?, 'test','test',?,?,'active')",(f'EXTRA-{i}',f'Extra {i}',self.activity['start'],self.activity['end'])).lastrowid
                db.execute("INSERT INTO registrations(user_id,activity_id,status,created) VALUES(3,?,'registered',?)",(activity,stamp()))
                db.execute("INSERT INTO reservations(user_id,equipment_id,start,end,status,created) VALUES(3,?,?,?,'reserved',?)",(equipment,self.activity['start'],self.activity['end'],stamp()))
        snapshot=self.model.snapshot(self.user)
        self.assertEqual(len(snapshot['registrations']),50)
        self.assertEqual(len(snapshot['reservations']),50)
        self.assertEqual(snapshot['momentum']['active_registrations'],60)
        self.assertEqual(snapshot['momentum']['pickup_reservations'],60)

    def test_activity_cancel_preserves_independent_and_borrowed(self):
        reg=self.cmd('register',{'id':1})['id']
        ids=self.reserve((1,2),registration_id=reg)['ids']
        self.reserve((3,))
        with self.database.transaction() as db:db.execute("UPDATE reservations SET status='borrowed' WHERE id=?",(ids[0],))
        self.cmd('cancel_activity',{'id':1,'reason':'weather'},self.admin)
        self.assertEqual([r['status'] for r in self.fetch('reservations')],['borrowed','cancelled','reserved'])

    def test_restriction_not_extended_by_new_violation(self):
        t=now()
        with patch('models.platform.now',return_value=t):
            with self.database.transaction() as db:
                for i in range(3):self.model.violation(db,3,'overdue',100+i,stamp(),'proof','effective')
        end=self.fetch('restrictions')[0]['end']
        with patch('models.platform.now',return_value=t+timedelta(days=1)):
            with self.database.transaction() as db:self.model.violation(db,3,'overdue',104,stamp(),'proof','effective')
        self.assertEqual(len(self.fetch('restrictions')),1)
        self.assertEqual(self.fetch('restrictions')[0]['end'],end)

    def test_seven_day_appeal_boundary(self):
        t=now().replace(microsecond=0)
        with patch('models.platform.now',return_value=t):
            with self.database.transaction() as db:
                first=self.model.violation(db,3,'overdue',901,stamp(),'proof','effective')
                second=self.model.violation(db,3,'overdue',902,stamp(),'proof','effective')
        with patch('models.platform.now',return_value=t+timedelta(days=8)):
            with self.assertRaises(DomainError):self.cmd('appeal',{'id':first,'reason':'unread'})
            self.cmd('violation_detail',{'id':first})
            self.cmd('violation_detail',{'id':second})
        with patch('models.platform.now',return_value=t+timedelta(days=15)):
            self.cmd('appeal',{'id':first,'reason':'on boundary'})
        with patch('models.platform.now',return_value=t+timedelta(days=15,seconds=1)):
            with self.assertRaises(DomainError):self.cmd('appeal',{'id':second,'reason':'too late'})

    def test_statistics_all_event_boundaries_and_revocation(self):
        left='2026-02-01T16:00:00+00:00';right='2026-02-08T16:00:00+00:00'
        with self.database.transaction() as db:
            db.execute('UPDATE activities SET first_published=NULL')
            db.execute('UPDATE activities SET first_published=? WHERE id=1',(left,))
            db.execute('UPDATE activities SET first_published=? WHERE id=2',(right,))
            for i,event in enumerate((left,right)):
                db.execute("INSERT INTO reservations(user_id,equipment_id,start,end,status,returned) VALUES(3,1,?,?,'completed',?)",(event,event,event))
                db.execute("INSERT INTO violations(user_id,kind,object_id,event_time,status) VALUES(3,'damage',?,?,'effective')",(100+i,event))
            db.execute("INSERT INTO violations(user_id,kind,object_id,event_time,status) VALUES(3,'damage',200,?,'revoked')",(left,))
        stats=self.model.statistics(self.admin,left,right)
        self.assertEqual(stats['首次发布活动'],1)
        self.assertEqual(stats['完成借还'],1)
        self.assertEqual(stats['有效违规'],1)

    def test_activity_detail_preserves_draft_permissions(self):
        with self.database.transaction() as db:db.execute("UPDATE activities SET status='draft' WHERE id=1")
        with self.assertRaises(DomainError):self.model.activity_detail(self.user,1)
        self.assertEqual(self.model.activity_detail(self.leader,1)['id'],1)
