"""Exercise the extracted submission using the real HTTP and browser entry points."""
import contextlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


ARCHIVE = Path(__file__).resolve().parent
QA = ARCHIVE / 'qa'
TITLE = '协同验收 · 校园绿道徒步'


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


@contextlib.contextmanager
def running(project, port, lab_database, log):
    address = f'http://127.0.0.1:{port}'
    with log.open('wb') as output:
        process = subprocess.Popen(
            [sys.executable, 'src/app.py', '--demo', '--port', str(port), '--database', str(lab_database)],
            cwd=project, stdout=output, stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(75):
                if process.poll() is not None:
                    raise RuntimeError(f'Start failed, see {log.name}')
                try:
                    with urlopen(address, timeout=0.5) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError('Application start timed out')
            yield address
        finally:
            process.terminate()
            process.wait(timeout=10)


def login(browser, address, role):
    page = browser.new_page(viewport={'width': 1200, 'height': 730}, reduced_motion='reduce')
    page.goto(address)
    page.locator(f'[data-demo="{role}"]').click()
    page.locator('#auth-form button').click()
    page.get_by_role('heading', name='你的力量，从这里开始').wait_for()
    return page


def capture(page, name, locator=None):
    target = page.locator(locator) if locator else page
    target.screenshot(path=str(QA / f'{name}.png'), animations='disabled', caret='hide')


def verify_browser(browser, address):
    leader = login(browser, address, 'leader')
    leader.locator('nav [data-page="leader"]').click()
    leader.locator('[data-action="new_activity"]').click()
    fields = {
        'title': TITLE, 'description': '结伴进行约 5 公里的轻量步行。',
        'route': '图书馆 → 北门绿道 → 中心广场', 'place': '图书馆正门',
        'safety': '请带水并穿防滑鞋，恶劣天气听从领队安排。',
    }
    for name, value in fields.items():
        leader.locator(f'[name="{name}"]').fill(value)
    leader.locator('#modal-form [type="submit"]').click()
    leader.locator('#modal').wait_for(state='hidden')
    leader.locator('[data-action="submit_activity"]').click()
    leader.locator('[data-action="submit_activity"]').wait_for(state='hidden')
    leader.get_by_text(TITLE, exact=True).wait_for()
    capture(leader, 'leader')

    admin = login(browser, address, 'admin')
    admin.locator('nav [data-page="admin"]').click()
    admin.get_by_text(TITLE, exact=True).wait_for()
    capture(admin, 'admin')
    admin.locator('[data-action="review_activity"]').click()
    admin.locator('[name="reason"]').fill('路线及安全提示符合要求。')
    admin.locator('#modal-form [type="submit"]').click()
    admin.locator('[data-action="review_activity"]').wait_for(state='hidden')

    user = login(browser, address, 'user')
    user.set_viewport_size({'width': 1200, 'height': 1040})
    card = user.locator('#sessions article').filter(has_text=TITLE)
    card.locator('[data-action="activity"]').click()
    user.locator('#modal-title').filter(has_text=TITLE).wait_for()
    capture(user, 'activity', '#modal')
    user.locator('#modal-form [type="submit"]').click()
    user.locator('#modal').wait_for(state='hidden')
    user.locator('nav [data-page="records"]').click()
    cancel_buttons = user.locator('[data-action="cancel_reservation"]')
    existing = set(cancel_buttons.evaluate_all("elements => elements.map(el => el.dataset.id)"))
    registration = user.locator('.row').filter(has_text=TITLE)
    registration.locator('[data-action="linked_reserve"]').click()
    user.locator('[name="equipment"]').first.check()
    capture(user, 'reservation', '#modal')
    user.locator('#modal-form [type="submit"]').click()
    user.locator('#modal').wait_for(state='hidden')
    current = set(cancel_buttons.evaluate_all("elements => elements.map(el => el.dataset.id)"))
    related = current - existing
    assert len(related) == 1, related
    linked = user.locator(f'[data-action="cancel_reservation"][data-id="{related.pop()}"]')
    linked.wait_for()
    registration.locator('[data-action="cancel_registration"]').click()
    user.locator('[name="reason"]').fill('联动验收：取消活动报名。')
    user.locator('#modal-form [type="submit"]').click()
    user.locator('#modal').wait_for(state='hidden')
    linked.wait_for(state='hidden')
    assert set(cancel_buttons.evaluate_all("elements => elements.map(el => el.dataset.id)")) == existing


def verify_database(path):
    with contextlib.closing(sqlite3.connect(path)) as con:
        assert con.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        assert con.execute('PRAGMA foreign_key_check').fetchall() == []
        assert con.execute('PRAGMA journal_mode').fetchone() == ('wal',)
        tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        assert 'demo_versions' in tables and len(tables) == 15, tables
        states = con.execute('''SELECT a.status, r.status, b.status FROM activities a
            JOIN registrations r ON r.activity_id=a.id JOIN reservations b ON b.registration_id=r.id
            WHERE a.title=?''', (TITLE,)).fetchall()
        assert states == [('published', 'cancelled', 'cancelled')], states
        events = con.execute("SELECT action FROM audit WHERE action IN ('review_activity','cancel_registration')").fetchall()
        assert {item[0] for item in events} == {'review_activity', 'cancel_registration'}, events
        print(f'SQLite {sqlite3.sqlite_version}: 14 application tables and 1 demo version table; WAL; integrity and foreign-key checks passed.')


def main():
    QA.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='unsad-lab11-') as folder:
        root = Path(folder)
        with ZipFile(ARCHIVE / 'Lab11_KsMuscle_Runnable.zip') as bundle:
            bundle.extractall(root)
        database = root / 'src' / 'data' / 'platform.sqlite3'
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel='msedge', headless=True)
            with running(root, free_port(), database, QA / 'startup.log') as address:
                verify_browser(browser, address)
            with running(root, free_port(), database, QA / 'restart.log') as address:
                page = login(browser, address, 'user')
                page.locator('nav [data-page="records"]').click()
                page.locator('.row').filter(has_text=TITLE).get_by_text('已取消').wait_for()
            verify_database(database)
            print(f'Edge {browser.version}: extracted bundle started, three roles verified, cancellation persisted after restart.')
            browser.close()


if __name__ == '__main__':
    main()
