// Optional UI verification: npm.cmd install --prefix .tmp playwright
// Uses installed Microsoft Edge; creates an isolated fixture DB under .tmp.
const { chromium } = require('../.tmp/node_modules/playwright');
const { spawn } = require('node:child_process');
const { mkdirSync } = require('node:fs');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  mkdirSync('.tmp', { recursive: true });
  const port = 18000 + Math.floor(Math.random() * 1000);
  const server = spawn('python', ['src/app.py', '--demo', '--port', String(port), '--database', `.tmp/ui-${port}.sqlite3`], { windowsHide: true });
  let browser;
  try {
    await new Promise((ok, fail) => {
      const timer = setTimeout(() => fail(new Error('Server startup timed out')), 15000);
      server.stdout.on('data', data => { if (data.toString().includes('TrailTogether:')) { clearTimeout(timer); ok(); } });
      server.on('error', fail);
    });
    browser = await chromium.launch({ channel: 'msedge', headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(`http://127.0.0.1:${port}`);
    await page.locator('[data-language]').click();
    await page.getByRole('heading',{name:'Welcome back'}).waitFor();
    await page.locator('[name=account]').fill('unfinished@example.test');
    await page.locator('[data-language]').click();
    assert.equal(await page.locator('[name=account]').inputValue(),'unfinished@example.test');
    await page.locator('[data-language]').click();
    await page.reload();
    await page.getByRole('heading',{name:'Welcome back'}).waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'),'en');
    await page.locator('[name=account]').fill('unknown@example.test');
    await page.locator('[name=password]').fill('IncorrectPassword!');
    await page.locator('#auth-form button').click();
    await page.getByText('Incorrect account or password.',{exact:false}).waitFor();
    await page.locator('[data-language]').click();
    const login = async role => {
      await page.locator(`[data-demo="${role}"]`).click();
      await page.locator('#auth-form button').click();
      await page.locator('h1').filter({ hasText: '把周末' }).waitFor();
    };
    await login('user');
    await page.screenshot({ path: '.tmp/desktop.png', fullPage: true });
    await page.locator('[data-action="activity"]').first().click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('nav [data-page="records"]').click();
    await page.locator('[data-action="linked_reserve"]').click();
    await page.locator('[name="equipment"]').first().check();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    assert.equal(await page.locator('[data-action="cancel_reservation"]').count(), 1);
    await page.locator('[data-action="cancel_registration"]').click();
    await page.locator('[name="reason"]').fill('浏览器验收：取消行程');
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.waitForFunction(() => document.querySelectorAll('[data-action="cancel_reservation"]').length === 0);
    await page.locator('[data-action="logout"]').click();
    await login('leader');
    await page.locator('nav [data-page="leader"]').click();
    await page.locator('[data-action="new_activity"]').click();
    for (const [name, value] of Object.entries({ title: '浏览器验收徒步', description: '测试创建、审核与发布流程', route: '入口到山顶', place: '公园入口', safety: '携带饮水，注意安全' })) {
      await page.locator(`[name="${name}"]`).fill(value);
    }
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('[data-action="submit_activity"]').click();
    await page.locator('[data-action="submit_activity"]').waitFor({ state: 'hidden' });
    await page.locator('[data-action="logout"]').click();
    await login('admin');
    await page.locator('nav [data-page="admin"]').click();
    await page.locator('[data-action="review_activity"]').click();
    await page.locator('[name="reason"]').fill('路线与安全信息符合要求');
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('[data-action="review_activity"]').waitFor({ state: 'hidden' });
    await page.locator('nav [data-page="audit"]').click();
    await page.locator('[data-action="weekly"]').click();
    await page.locator('#report .stat').first().waitFor();
    await page.locator('[data-action="audit_query"]').click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('#report table').waitFor();
    await page.locator('nav [data-page="activities"]').click();
    await page.locator('[data-language]').click();
    await page.getByRole('heading',{name:'Make room for the outdoors'}).waitFor();
    await page.locator('nav [data-page="admin"]').click();
    await page.getByRole('heading',{name:'People & permissions'}).waitFor();
    await page.locator('[data-action="manage_user"]').first().click();
    await page.getByText('Confirm administrator password',{exact:true}).waitFor();
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
    await page.locator('nav [data-page="activities"]').click();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: '.tmp/mobile.png', fullPage: true });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth), false, 'Mobile page overflows');
    assert.deepEqual(errors, []);
    console.log('PASS: registration, linked reservation, cancellation cascade, activity draft/review, statistics, audit, mobile layout; no browser errors.');
    console.log('Screenshots:', resolve('.tmp/desktop.png'), resolve('.tmp/mobile.png'));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
