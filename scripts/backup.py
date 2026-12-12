"""Online SQLite backup and isolated recovery drill; never overwrites the source."""
import argparse
import hashlib
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path


def inspect(connection):
    tables=[r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {'integrity':connection.execute('PRAGMA integrity_check').fetchone()[0],
            'foreign_keys':connection.execute('PRAGMA foreign_key_check').fetchall(),
            'counts':{table:connection.execute('SELECT COUNT(*) FROM "'+table+'"').fetchone()[0] for table in tables},
            'digests':{table:hashlib.sha256(json.dumps(connection.execute('SELECT * FROM "'+table+'" ORDER BY rowid').fetchall(),ensure_ascii=False).encode()).hexdigest() for table in tables}}


def backup(source, destination):
    source=Path(source).resolve();destination=Path(destination).resolve()
    if source==destination or destination.exists():raise ValueError('Destination must be a new file')
    if not source.is_file():raise ValueError('Source database does not exist')
    destination.parent.mkdir(parents=True,exist_ok=True)
    begin=time.monotonic()
    with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as live, sqlite3.connect(destination) as copy:
        live.backup(copy)
        evidence=inspect(copy)
    restored=destination.with_suffix('.recovered.sqlite3')
    if restored.exists():raise ValueError('Recovery target already exists')
    with sqlite3.connect(destination) as copy,sqlite3.connect(restored) as recovery:
        copy.backup(recovery)
        recovered=inspect(recovery)
    report={'created':datetime.now(timezone.utc).isoformat(),'source':str(source),'backup':str(destination),'restored':str(restored),'recovery_seconds':time.monotonic()-begin,'backup_snapshot':evidence,'restored_snapshot':recovered,'pass':evidence==recovered and recovered['integrity']=='ok' and not recovered['foreign_keys']}
    destination.with_suffix('.report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('destination');args=parser.parse_args()
    result=backup(args.source,args.destination)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    raise SystemExit(0 if result['pass'] else 1)
