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
"""


class Database:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)
            for table in ('notification_outbox','notifications'):
                columns={r['name'] for r in db.execute(f'PRAGMA table_info({table})')}
                if 'message_key' not in columns:db.execute(f'ALTER TABLE {table} ADD COLUMN message_key TEXT')
                if 'message_params' not in columns:db.execute(f'ALTER TABLE {table} ADD COLUMN message_params TEXT')
                for record in db.execute(f'SELECT id,message FROM {table} WHERE message_key IS NULL').fetchall():
                    key,params=payload(record['message'])
                    db.execute(f'UPDATE {table} SET message_key=?,message_params=? WHERE id=?',(key,json.dumps(params,ensure_ascii=False),record['id']))
            db.commit()
            db.execute('PRAGMA journal_mode=WAL')
            db.commit()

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
