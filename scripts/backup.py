"""Online SQLite backup and isolated recovery drill; never overwrites the source."""
import argparse
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def inspect(connection):
    tables=[r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {'integrity':connection.execute('PRAGMA integrity_check').fetchone()[0],
            'foreign_keys':connection.execute('PRAGMA foreign_key_check').fetchall(),
            'counts':{table:connection.execute('SELECT COUNT(*) FROM "'+table+'"').fetchone()[0] for table in tables},
            'digests':{table:hashlib.sha256(json.dumps(connection.execute('SELECT * FROM "'+table+'" ORDER BY rowid').fetchall(),ensure_ascii=False,default=lambda blob:blob.hex()).encode()).hexdigest() for table in tables}}


def backup(source, destination, cleanup_journal=None):
    source=Path(source).resolve();destination=Path(destination).resolve()
    if source==destination or destination.exists():raise ValueError('Destination must be a new file')
    if not source.is_file():raise ValueError('Source database does not exist')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as live, closing(sqlite3.connect(destination)) as copy:
        live.backup(copy)
        evidence=inspect(copy)
    recovery_point=datetime.now(timezone.utc)
    begin=time.monotonic()
    restored=destination.with_suffix('.recovered.sqlite3')
    if restored.exists():raise ValueError('Recovery target already exists')
    with closing(sqlite3.connect(destination)) as copy, closing(sqlite3.connect(restored)) as recovery:
        copy.backup(recovery)
        recovered=inspect(recovery)
    verified_copy=evidence==recovered
    if cleanup_journal:
        recovered=replay_cleanup(restored,cleanup_journal)
    report={'created':datetime.now(timezone.utc).isoformat(),'recovery_point':recovery_point.isoformat(),
            'source':str(source),'backup':str(destination),'restored':str(restored),'recovery_seconds':time.monotonic()-begin,
            'cleanup_replayed':bool(cleanup_journal),'backup_snapshot':evidence,'restored_snapshot':recovered,
            'pass':verified_copy and recovered['integrity']=='ok' and not recovered['foreign_keys']}
    destination.with_suffix('.report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    return report


def replay_cleanup(restored, journal_source):
    """Apply cleanup entries retained outside the backup before reopening service."""
    with closing(sqlite3.connect(Path(journal_source).resolve().as_uri()+'?mode=ro',uri=True)) as journal:
        entries = journal.execute("SELECT kind,object_id,created,actor_id FROM cleanup_entries WHERE kind='evidence_files'").fetchall()
    with closing(sqlite3.connect(restored)) as destination, destination:
        destination.executemany('DELETE FROM evidence_files WHERE id=?',[(entry[1],) for entry in entries])
        destination.executemany('INSERT OR IGNORE INTO cleanup_entries(kind,object_id,created,actor_id) VALUES(?,?,?,?)',entries)
        return inspect(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('destination')
    parser.add_argument('--cleanup-journal',help='Latest surviving database containing cleanup entries')
    args=parser.parse_args()
    result=backup(args.source,args.destination,args.cleanup_journal)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    raise SystemExit(0 if result['pass'] else 1)
