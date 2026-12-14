import json
import sys
import tempfile
import threading
import unittest
from datetime import timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from app import seed
from controllers.http import Server
from models.database import Database
from models.platform import Platform, now, row, stamp


class GuideTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        database = Database(Path(directory) / 'guide.sqlite3')
        seed(database)
        self.database = database
        self.model = Platform(database)
        with database.read() as connection:
            self.leader = row(connection, 'users', 2)
        self.server = Server(('127.0.0.1', 0), self.model, demo=True)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.base = f'http://127.0.0.1:{self.server.server_port}/api/'
        request = Request(self.base + 'login', data=json.dumps({
            'account': 'user@example.test', 'password': 'TrailDemo2026!'
        }).encode(), headers={'Content-Type': 'application/json', 'X-Requested-With': 'TrailTogether'})
        with urlopen(request, timeout=5) as response:
            self.cookie = response.headers['Set-Cookie'].split(';', 1)[0]

    def guide(self, query):
        request = Request(self.base + 'guide' + query, headers={'Cookie': self.cookie})
        with urlopen(request, timeout=5) as response:
            return json.load(response)['data']

    def test_catalog_and_bilingual_content(self):
        self.assertEqual([sport['id'] for sport in self.guide('')['sports']],
                         ['hiking', 'walking', 'strength', 'core'])
        for sport in ('hiking', 'walking', 'strength', 'core'):
            guide = self.guide('?sport=' + sport + '&lang=en')['guide']
            self.assertEqual(len(guide['steps']), 4)
            self.assertTrue(guide['kit'])
        self.assertIn('Trekking pole', self.guide('?equipment=trekking%20poles&lang=en')['title'])
        self.assertIn('Equipment checks', self.guide('?equipment=backpack&lang=en')['title'])

    def test_activity_context_fallback_and_access(self):
        details = self.guide('?activity_id=1')
        self.assertEqual(details['guide']['sport'], 'hiking')
        self.assertEqual(set(details['activity']), {'id', 'title', 'start', 'end', 'place', 'route', 'safety'})
        with self.database.transaction() as connection:
            connection.execute('UPDATE activities SET sport_type=NULL WHERE id=1')
            connection.execute("UPDATE activities SET status='draft' WHERE id=2")
        self.assertIsNone(self.guide('?activity_id=1')['guide'])
        self.assertEqual(self.guide('?activity_id=1&sport=walking')['guide']['sport'], 'walking')
        for query, status in (('?activity_id=2', 403), ('?activity_id=999999', 404), ('?sport=invalid', 400)):
            with self.assertRaises(HTTPError) as error:
                self.guide(query)
            self.assertEqual(error.exception.code, status)
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base + 'guide', timeout=5)
        self.assertEqual(error.exception.code, 401)

    def test_draft_sport_type_optional_and_preserved_for_old_callers(self):
        start = now() + timedelta(days=2)
        draft = {
            'title': 'Draft', 'description': 'Introduction', 'route': 'Track', 'place': 'Park',
            'start': stamp(start), 'end': stamp(start + timedelta(hours=1)),
            'difficulty': '入门', 'capacity': 10, 'safety': 'Follow the leader',
        }
        self.model.command(self.leader, 'save_activity', {**draft, 'sport_type': 'core'}, 'new')
        with self.database.read() as connection:
            record = connection.execute("SELECT id FROM activities WHERE title='Draft'").fetchone()
        activity_id = record['id']
        self.model.command(self.leader, 'save_activity', {**draft, 'id': activity_id}, 'legacy-edit')
        self.assertEqual(self.model.activity_detail(self.leader, activity_id)['sport_type'], 'core')
        self.model.command(self.leader, 'save_activity', {**draft, 'id': activity_id, 'sport_type': ''}, 'clear')
        self.assertIsNone(self.model.activity_detail(self.leader, activity_id)['sport_type'])
