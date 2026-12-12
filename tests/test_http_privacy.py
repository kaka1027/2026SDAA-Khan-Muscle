import csv
import io
import json
import threading
import unittest
import urllib.error
import urllib.request
import test_platform as fixtures
from controllers.http import Server


class PrivacyHTTPTests(unittest.TestCase):
    setUp=fixtures.PlatformTests.setUp
    tearDown=fixtures.PlatformTests.tearDown

    def test_disabled_management_and_csv_formula_injection(self):
        self.model.command(self.user,'register',{'id':1},'fixture')
        with self.database.transaction() as db:
            db.execute("UPDATE users SET name='=HYPERLINK(secret)' WHERE id=3")
        server=Server(('127.0.0.1',0),self.model,True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        leader=self.model.login({'account':self.leader['account'],'password':'TrailDemo2026!'})['token']
        admin=self.model.login({'account':self.admin['account'],'password':'TrailDemo2026!'})['token']
        def get(path,token):return urllib.request.urlopen(urllib.request.Request(base+path,headers={'Cookie':'session='+token}))
        try:
            with get('/api/roster?id=1&lang=en',leader) as response:
                rows=list(csv.reader(io.StringIO(response.read().decode('utf-8-sig'))))
            self.assertEqual(rows[0],['Name','Masked contact','Status'])
            self.assertTrue(rows[1][0].startswith("'="))
            self.assertNotIn('user@example.test',str(rows))
            with self.database.transaction() as db:db.execute('UPDATE users SET active=0 WHERE id IN (1,2)')
            for path,token in [('/api/roster?id=1',leader),('/api/audit',admin),('/api/statistics?start=2026-01-01T00:00:00Z&end=2027-01-01T00:00:00Z',admin)]:
                with self.assertRaises(urllib.error.HTTPError) as caught:get(path,token)
                self.assertEqual(caught.exception.code,403);caught.exception.close()
            with get('/api/state',admin) as response:state=json.load(response)['data']
            self.assertNotIn('users',state)
            self.assertEqual(state['reservations'],[])
            with self.database.read() as db:
                failures=[dict(r) for r in db.execute("SELECT * FROM audit WHERE result='failure'")]
            self.assertEqual(len(failures),3)
            self.assertNotIn('Ctmvj',str(failures))
            self.assertNotIn(leader,str(failures))
        finally:server.shutdown();server.server_close();thread.join()
