"""SQLite persistence. Every command runs in an immediate transaction."""
import sqlite3
import json
from contextlib import closing, contextmanager
from pathlib import Path
from models.messages import payload

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, account TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user', active INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS resets(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS operations(user_id INTEGER,token TEXT,signature TEXT,result TEXT,PRIMARY KEY(user_id,token));
CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY,owner_id INTEGER REFERENCES users(id),title TEXT,description TEXT,route TEXT,place TEXT,start TEXT,end TEXT,deadline TEXT,difficulty TEXT,capacity INTEGER,safety TEXT,status TEXT DEFAULT 'draft',reason TEXT,created TEXT,first_published TEXT);
CREATE TABLE IF NOT EXISTS registrations(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),activity_id INTEGER REFERENCES activities(id),status TEXT DEFAULT 'registered',created TEXT,checkin TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS active_registration ON registrations(user_id,activity_id) WHERE status IN ('registered','checked_in','completed');
CREATE TABLE IF NOT EXISTS equipment(id INTEGER PRIMARY KEY,owner_id INTEGER REFERENCES users(id),asset TEXT UNIQUE,name TEXT,type TEXT,description TEXT,place TEXT,available_from TEXT,available_to TEXT,status TEXT DEFAULT 'pending',reason TEXT);
CREATE TABLE IF NOT EXISTS reservations(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),equipment_id INTEGER REFERENCES equipment(id),registration_id INTEGER REFERENCES registrations(id),start TEXT,end TEXT,status TEXT DEFAULT 'reserved',created TEXT,borrowed TEXT,returned TEXT,condition TEXT,note TEXT,risk TEXT);
CREATE TABLE IF NOT EXISTS violations(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),kind TEXT,object_id INTEGER,event_time TEXT,evidence TEXT,status TEXT DEFAULT 'pending',used INTEGER DEFAULT 0,notified TEXT,UNIQUE(kind,object_id));
CREATE TABLE IF NOT EXISTS restrictions(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),start TEXT,end TEXT,basis TEXT,revoked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS appeals(id INTEGER PRIMARY KEY,violation_id INTEGER UNIQUE REFERENCES violations(id),user_id INTEGER REFERENCES users(id),reason TEXT,status TEXT DEFAULT 'pending',decision TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS notification_outbox(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),message TEXT,created TEXT,delivered INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),message TEXT,created TEXT,read INTEGER DEFAULT 0,outbox_id INTEGER UNIQUE REFERENCES notification_outbox(id));
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor_id INTEGER,role TEXT,created TEXT,action TEXT,object_type TEXT,object_id INTEGER,request_id TEXT,summary TEXT,result TEXT);
CREATE INDEX IF NOT EXISTS reservation_schedule ON reservations(equipment_id,status,start,end);
CREATE INDEX IF NOT EXISTS registration_activity ON registrations(activity_id,status);
CREATE INDEX IF NOT EXISTS notification_user ON notifications(user_id,id);
CREATE INDEX IF NOT EXISTS reservation_user ON reservations(user_id,id);
CREATE INDEX IF NOT EXISTS reservation_registration ON reservations(registration_id);
CREATE INDEX IF NOT EXISTS registration_user ON registrations(user_id,id);
CREATE INDEX IF NOT EXISTS outbox_pending ON notification_outbox(delivered,id);
CREATE TABLE IF NOT EXISTS equipment_revisions(id INTEGER PRIMARY KEY,equipment_id INTEGER NOT NULL REFERENCES equipment(id),details TEXT NOT NULL,status TEXT NOT NULL,reason TEXT,created TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS equipment_open_revision ON equipment_revisions(equipment_id) WHERE status IN ('draft','pending');
CREATE TABLE IF NOT EXISTS capacity_requests(id INTEGER PRIMARY KEY,activity_id INTEGER NOT NULL REFERENCES activities(id),capacity INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',reason TEXT,created TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS capacity_pending ON capacity_requests(activity_id) WHERE status='pending';
CREATE TABLE IF NOT EXISTS cancellation_requests(id INTEGER PRIMARY KEY,registration_id INTEGER NOT NULL REFERENCES registrations(id),user_id INTEGER NOT NULL REFERENCES users(id),reason TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',decision TEXT,created TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS cancellation_pending ON cancellation_requests(registration_id) WHERE status='pending';
CREATE TABLE IF NOT EXISTS transfers(id INTEGER PRIMARY KEY,source_id INTEGER NOT NULL REFERENCES users(id),owner_id INTEGER NOT NULL REFERENCES users(id),scope TEXT,object_id INTEGER,manifest TEXT NOT NULL,confirmed INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'pending',reason TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS replacements(id INTEGER PRIMARY KEY,reservation_id INTEGER NOT NULL REFERENCES reservations(id),original_id INTEGER NOT NULL REFERENCES equipment(id),equipment_id INTEGER NOT NULL REFERENCES equipment(id),status TEXT NOT NULL DEFAULT 'pending',created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS verification_codes(id TEXT PRIMARY KEY,account TEXT NOT NULL,purpose TEXT NOT NULL,ip TEXT NOT NULL,digest TEXT NOT NULL,created TEXT NOT NULL,failures INTEGER NOT NULL DEFAULT 0,used INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS verification_contact ON verification_codes(account,created);
CREATE INDEX IF NOT EXISTS verification_ip ON verification_codes(ip,created);
CREATE TABLE IF NOT EXISTS login_failures(account TEXT NOT NULL,ip TEXT NOT NULL,created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS login_failure_time ON login_failures(created);
CREATE TABLE IF NOT EXISTS login_blocks(kind TEXT NOT NULL,subject TEXT NOT NULL,until TEXT NOT NULL,PRIMARY KEY(kind,subject));
CREATE TABLE IF NOT EXISTS verified_contacts(account TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),verified TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reservation_events(id INTEGER PRIMARY KEY,reservation_id INTEGER,actor_id INTEGER NOT NULL,action TEXT NOT NULL,request_id TEXT NOT NULL,created TEXT NOT NULL,detail TEXT,UNIQUE(actor_id,action,request_id,reservation_id));
CREATE TABLE IF NOT EXISTS scheduled_failures(task TEXT PRIMARY KEY,request_id TEXT NOT NULL,created TEXT NOT NULL,reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence_files(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,object_id INTEGER NOT NULL,actor_id INTEGER NOT NULL,media_type TEXT NOT NULL,content BLOB NOT NULL,created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS evidence_object ON evidence_files(kind,object_id);
CREATE TABLE IF NOT EXISTS cleanup_entries(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,object_id INTEGER NOT NULL,created TEXT NOT NULL,actor_id INTEGER NOT NULL,UNIQUE(kind,object_id));
CREATE TABLE IF NOT EXISTS review_closures(kind TEXT NOT NULL,object_id INTEGER NOT NULL,closed TEXT NOT NULL,PRIMARY KEY(kind,object_id));
"""

ADDED_COLUMNS = {
    'sessions': {'last_seen': 'TEXT'},
    'activities': {'aborted': 'INTEGER NOT NULL DEFAULT 0', 'submitted_by': 'INTEGER', 'sport_type': 'TEXT'},
    'equipment': {'opens': 'TEXT', 'closes': 'TEXT', 'locked': 'INTEGER NOT NULL DEFAULT 0',
                  'revision_id': 'INTEGER', 'submitted_by': 'INTEGER', 'review_token': 'TEXT'},
    'equipment_revisions': {'submitted_by': 'INTEGER'},
    'capacity_requests': {'submitted_by': 'INTEGER'},
    'reservations': {'received': 'TEXT', 'received_logged': 'TEXT', 'terms': 'TEXT', 'batch': 'TEXT', 'term_issue': 'TEXT'},
    'violations': {'read_at': 'TEXT', 'severity': 'TEXT'},
    'restrictions': {'settled': 'INTEGER NOT NULL DEFAULT 0'},
    'operations': {'request_id': 'TEXT'},
    'scheduled_failures': {'object_type': 'TEXT', 'object_id': 'INTEGER'},
    'notification_outbox': {'attempts': 'INTEGER NOT NULL DEFAULT 0', 'retry_at': 'TEXT', 'failure': 'TEXT'},
}


class Database:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)
            db.execute('BEGIN IMMEDIATE')
            for table, additions in ADDED_COLUMNS.items():
                columns = {r['name'] for r in db.execute(f'PRAGMA table_info({table})')}
                for name, declaration in additions.items():
                    if name not in columns:
                        db.execute(f'ALTER TABLE {table} ADD COLUMN {name} {declaration}')
            db.execute('CREATE INDEX IF NOT EXISTS reservation_user_batch ON reservations(user_id,batch) WHERE batch IS NOT NULL')
            db.execute('CREATE INDEX IF NOT EXISTS operation_request ON operations(user_id,request_id)')
            db.execute("CREATE INDEX IF NOT EXISTS open_pickup_schedule ON reservations(start) WHERE status='reserved'")
            self.migrate_records(db)
            for table in ('notification_outbox','notifications'):
                columns={r['name'] for r in db.execute(f'PRAGMA table_info({table})')}
                if 'message_key' not in columns:db.execute(f'ALTER TABLE {table} ADD COLUMN message_key TEXT')
                if 'message_params' not in columns:db.execute(f'ALTER TABLE {table} ADD COLUMN message_params TEXT')
                for record in db.execute(f"""SELECT id,message FROM {table} WHERE message_key IS NULL OR
                    (message_key='legacy.text' AND (message LIKE '违规 #% 已撤销：%' OR message LIKE '活动 #% 名额调整已处理：%'))""").fetchall():
                    key,params=payload(record['message'])
                    db.execute(f'UPDATE {table} SET message_key=?,message_params=? WHERE id=?',(key,json.dumps(params,ensure_ascii=False),record['id']))
            db.commit()
            db.execute('PRAGMA journal_mode=WAL')
            db.commit()

    @staticmethod
    def migrate_records(db):
        if any(index['origin'] == 'u' for index in db.execute('PRAGMA index_list(appeals)')):
            db.execute('ALTER TABLE appeals RENAME TO old_appeals')
            db.execute("""CREATE TABLE appeals(id INTEGER PRIMARY KEY,violation_id INTEGER REFERENCES violations(id),
                          user_id INTEGER REFERENCES users(id),reason TEXT,status TEXT DEFAULT 'pending',decision TEXT,created TEXT)""")
            db.execute('INSERT INTO appeals SELECT * FROM old_appeals')
            db.execute('DROP TABLE old_appeals')
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS pending_appeal ON appeals(violation_id) WHERE status='pending'")
        db.execute("UPDATE reservations SET received=returned WHERE status='completed' AND returned IS NOT NULL AND received IS NULL")
        db.execute("""UPDATE reservations SET terms=(SELECT json_object('asset',e.asset,'name',e.name,'place',e.place,
                      'available_from',e.available_from,'available_to',e.available_to,'opens',e.opens,'closes',e.closes,
                      'revision_id',e.revision_id) FROM equipment e WHERE e.id=reservations.equipment_id) WHERE terms IS NULL""")
        db.execute("UPDATE sessions SET last_seen=strftime('%Y-%m-%dT%H:%M:%S+00:00',expires,'-12 hours') WHERE last_seen IS NULL")
        db.execute("UPDATE activities SET submitted_by=owner_id WHERE status='pending' AND submitted_by IS NULL")
        db.execute("UPDATE equipment SET submitted_by=owner_id WHERE status='pending' AND submitted_by IS NULL")
        db.execute("""UPDATE capacity_requests SET submitted_by=(SELECT actor_id FROM audit
                      WHERE action='change_capacity' AND object_type='activities'
                      AND object_id=capacity_requests.activity_id AND created=capacity_requests.created
                      AND json_extract(CASE WHEN json_valid(summary) THEN summary END,'$.requested')=capacity_requests.capacity
                      AND result='success' ORDER BY id DESC LIMIT 1)
                      WHERE submitted_by IS NULL AND status='pending' AND created IS NOT NULL""")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=20)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        return db

    @contextmanager
    def read(self):
        db = self.connect()
        try:
            db.execute('PRAGMA query_only=ON')
            db.execute('BEGIN')
            yield db
        finally:
            db.close()

    @contextmanager
    def transaction(self):
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
