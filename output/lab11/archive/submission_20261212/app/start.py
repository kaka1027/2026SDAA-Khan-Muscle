import argparse
import os
import sys
import threading
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'vendor'))


def run_jobs(app, stop):
    from activity_model import sweep as sweep_activities
    from core import now, write
    from equipment_model import sweep as sweep_equipment
    from governance_model import sync_restrictions

    while not stop.is_set():
        try:
            with app.app_context(), write() as con:
                timestamp = now()
                sweep_activities(con, timestamp)
                sweep_equipment(con, timestamp)
                sync_restrictions(con, timestamp)
        except Exception:
            app.logger.exception('Automatic state update failed.')
        if stop.wait(30):
            return


def main():
    command = argparse.ArgumentParser(description='Outdoor Scheduling Lab 11')
    command.add_argument('--port', default=8011, type=int)
    command.add_argument('--db', type=Path, help='Alternative SQLite file path')
    args = command.parse_args()
    if not 1024 <= args.port <= 65535:
        command.error('port must be between 1024 and 65535')
    if sys.version_info[:2] != (3, 12):
        command.error('This bundle requires 64-bit Windows Python 3.12.')

    from app import create_app
    from waitress import serve
    app = create_app(args.db)
    stop = threading.Event()
    jobs = threading.Thread(target=run_jobs, args=(app, stop), name='business-clock', daemon=True)
    jobs.start()
    try:
        print(f'Open http://127.0.0.1:{args.port} in your browser.')
        print(f'Database: {app.config["DATABASE"]}')
        print('Press Ctrl+C to stop.')
        serve(app, host='127.0.0.1', port=args.port, threads=4)
    finally:
        stop.set()
        jobs.join(timeout=10)


if __name__ == '__main__':
    main()
