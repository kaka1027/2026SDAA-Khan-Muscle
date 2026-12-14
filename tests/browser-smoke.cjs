// Optional UI verification: npm.cmd install --prefix .tmp playwright
// Uses installed Microsoft Edge; creates an isolated fixture DB under .tmp.
const { chromium } = require('../.tmp/node_modules/playwright');
const { spawn } = require('node:child_process');
const { mkdirSync, mkdtempSync } = require('node:fs');
const { join, resolve } = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  mkdirSync('.tmp', { recursive: true });
  const fixture = mkdtempSync(join('.tmp','smoke-'));
  const port = 18000 + Math.floor(Math.random() * 1000);
  const server = spawn('python', ['src/app.py', '--demo', '--no-walkthrough', '--port', String(port), '--database', join(fixture,'demo.sqlite3')], { windowsHide: true });
  let browser;
  try {
    await new Promise((ok, fail) => {
      const timer = setTimeout(() => fail(new Error('Server startup timed out')), 15000);
      server.stdout.on('data', data => { if (data.toString().includes('TrailTogether:')) { clearTimeout(timer); ok(); } });
      server.on('error', fail);
    });
    browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(`http://127.0.0.1:${port}`);
    await page.locator('[data-language]:visible').click();
    await page.getByRole('heading',{name:'Welcome back'}).waitFor();
    await page.locator('[name=account]').fill('unfinished@example.test');
    await page.locator('[data-language]:visible').click();
    assert.equal(await page.locator('[name=account]').inputValue(),'unfinished@example.test');
    await page.locator('[data-language]:visible').click();
    await page.reload();
    await page.getByRole('heading',{name:'Welcome back'}).waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'),'en');
    await page.locator('[name=account]').fill('unknown@example.test');
    await page.locator('[name=password]').fill('IncorrectPassword!');
    await page.locator('#auth-form button').click();
    await page.getByText('Incorrect account or password.',{exact:false}).waitFor();
    assert.equal(await page.locator('.login-entrance').count(),0);
    await page.locator('[data-language]:visible').click();
    const login = async role => {
      await page.locator(`[data-demo="${role}"]`).click();
      await page.locator('#auth-form button').click();
      await page.locator('h1').filter({ hasText: '你的力量' }).waitFor();
    };
    const modelRequests = [];
    page.on('request',request=>{
      if (request.url().endsWith('/media/khan.glb')) modelRequests.push(request);
    });
    await page.evaluate(()=>{
      window.entryStages=[];
      const record=overlay=>window.entryStages.push({
        stage:overlay.dataset.stage,home:!!document.querySelector('.flow-hero'),
        blocked:document.querySelector('#app').inert
      });
      const watcher=new MutationObserver(records=>{
        for(const change of records){
          if(change.type==='attributes')record(change.target);
          for(const node of change.addedNodes){
            if(node.matches?.('.login-entrance')){
              record(node);
              watcher.observe(node,{attributes:true,attributeFilter:['data-stage']});
            }
          }
        }
      });
      watcher.observe(document.body,{childList:true});
    });
    await login('user');
    await page.locator('.login-entrance').waitFor({state:'detached'});
    assert.deepEqual(await page.evaluate(()=>window.entryStages),[
      {stage:'cover',home:false,blocked:true},
      {stage:'run',home:false,blocked:true},
      {stage:'reveal',home:true,blocked:true}
    ]);
    assert.equal(await page.locator('#app-main').evaluate(main=>main===document.activeElement),true);
    assert.equal(modelRequests.length,0);
    const homeKhan = page.locator('.home-shortcuts [data-page="coach"]');
    await homeKhan.evaluate(card=>card.scrollIntoView({block:'center',behavior:'instant'}));
    const viewer = page.locator('.khan-avatar model-viewer');
    await viewer.waitFor();
    await page.waitForFunction(()=>document.querySelector('model-viewer')?.currentTime>0);
    assert.deepEqual(await viewer.evaluate(model=>[...model.availableAnimations].sort()),['Stand','Wave']);
    await page.waitForFunction(()=>{
      const model=document.querySelector('model-viewer');
      return model?.animationName==='Stand' && model.paused;
    });
    assert.equal(modelRequests.length,1);
    await page.evaluate(()=>{
      window.khanDeckStart=undefined;
      function sample(){
        const cards=[...document.querySelectorAll('.sport-card')];
        if (cards.length===4) {
          const centers=cards.map(card=>{
            const rect=card.getBoundingClientRect();
            return rect.left+rect.width/2;
          });
          window.khanDeckStart=Math.max(...centers)-Math.min(...centers);
        } else requestAnimationFrame(sample);
      }
      requestAnimationFrame(sample);
    });
    await homeKhan.click();
    await page.waitForFunction(()=>window.khanDeckStart!==undefined);
    assert.ok(await page.evaluate(()=>window.khanDeckStart<42));
    await page.getByRole('heading',{name:'Khan 运动助手',exact:true}).waitFor();
    await page.waitForFunction(()=>{
      const model=document.querySelector('.guide-heading model-viewer');
      return model?.animationName==='Stand' && model.paused;
    });
    await page.locator('[data-guide-sport]').last().waitFor();
    assert.equal(await page.locator('[data-guide-sport]').count(),4);
    await page.waitForFunction(()=>[...document.querySelectorAll('.sport-card')]
      .every(card=>getComputedStyle(card).transform==='none'));
    await page.waitForFunction(()=>[...document.querySelectorAll('.sport-photo')].every(image=>image.complete&&image.naturalWidth));
    const deck = await page.locator('.sport-deck').boundingBox();
    await page.mouse.move(deck.x+deck.width*.64,deck.y+deck.height*.5);
    await page.waitForFunction(()=>[...document.querySelectorAll('.sport-card')]
      .filter(card=>getComputedStyle(card).transform!=='none').length>=3);
    await page.locator('.sport-card[data-guide-sport=hiking]').press('ArrowRight');
    assert.equal(await page.locator('.sport-card[data-guide-sport=walking]').evaluate(card=>card===document.activeElement),true);
    for (const sport of ['walking','strength','core','hiking']) {
      await page.locator('[data-guide-sport="'+sport+'"]').press('Enter');
      await page.locator('[data-guide-sport="'+sport+'"][aria-pressed=true]').waitFor();
      assert.equal(await page.locator('.guide-steps li').count(),4);
    }
    await page.waitForFunction(()=>document.querySelector('.guide-heading model-viewer')?.animationName==='Wave');
    assert.equal(await page.locator('[data-guide-sport=hiking]').evaluate(el=>el===document.activeElement),true);
    await page.locator('[data-guide-browse]').click();
    await page.locator('.sport-card[data-guide-sport=hiking]').click();
    await page.locator('.sport-guide-cover [data-flip-id=sport-hiking]').waitFor();
    assert.equal(await page.locator('.sport-guide-cover .sport-cover').evaluate(cover=>Flip.isFlipping(cover)),true);
    await page.locator('[data-guide-step="2"]').press('Enter');
    assert.equal(await page.locator('[data-guide-step="2"]').getAttribute('aria-expanded'),'true');
    await page.locator('[data-language]:visible').click();
    await page.getByText('Shoes with good grip and drinking water',{exact:true}).waitFor();
    assert.equal(await page.locator('[data-guide-step="2"]').getAttribute('aria-expanded'),'true');
    await page.locator('[data-catalog-type]').click();
    await page.locator('[name=catalog_type]').waitFor();
    assert.equal(await page.locator('[name=catalog_type]').inputValue(),'登山杖');
    await page.locator('[data-action=equipment_guide]').first().click();
    await page.getByText('Trekking pole use',{exact:true}).waitFor();
    await page.locator('#modal [data-language]').click();
    await page.getByText('登山杖使用',{exact:true}).waitFor();
    await page.locator('#modal [data-action=reserve]').click();
    await page.locator('#modal [name=start]').waitFor();
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
    await page.locator('nav [data-page="activities"]').click();
    await page.locator('[data-language]:visible').click();
    await page.getByRole('heading',{name:'Your strength starts here'}).waitFor();
    assert.equal(await page.locator('.hero').evaluate(el=>/[\u3400-\u9fff]/.test(el.innerText)),false,'Hero links must be fully translated');
    assert.equal(await page.locator('#content').evaluate(el=>/[\u3400-\u9fff]/.test(el.innerText)),false,'Activity cards must be fully translated');
    await page.locator('[data-action="activity"]').first().click();
    await page.locator('#modal-title').filter({hasText:'Into the hills · Baiyun Mountain hike'}).waitFor();
    assert.equal(await page.locator('#modal-body').evaluate(el=>/[\u3400-\u9fff]/.test(el.innerText)),false,'Activity details must be fully translated');
    await page.locator('[data-action=activity_guide]').click();
    await page.locator('[data-guide-sport=hiking][aria-pressed=true]').waitFor();
    await page.locator('.guide-activity').getByText('Baiyun Mountain South Gate Visitor Centre').waitFor();
    assert.equal(await page.locator('.guide-checklist').evaluate(el=>/[\u3400-\u9fff]/.test(el.innerText)),false,'Guide requirements must be fully translated');
    await page.locator('[data-language]:visible').click();
    await page.getByText('防滑鞋、饮水',{exact:true}).waitFor();
    await page.locator('[data-action=return_from_guide]').click();
    await page.locator('#modal-title').filter({hasText:'白云山轻徒步'}).waitFor();
    assert.equal(await page.locator('#modal-form [type=submit]').isVisible(),true,'Reading a guide must not register the user');
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
    await page.locator('[data-language]:visible').click();
    await page.locator('nav [data-page="equipment"]').click();
    await page.getByRole('heading',{name:'Fitness equipment',exact:true,level:1}).waitFor();
    assert.equal(await page.locator('#content').evaluate(el=>/[\u3400-\u9fff]/.test(el.innerText)),false,'Equipment cards must be fully translated');
    await page.locator('nav [data-page="activities"]').click();
    await page.getByRole('heading',{name:'Your strength starts here'}).waitFor();
    await page.locator('[data-language]:visible').click();
    await page.getByRole('heading',{name:'一起走进山野 · 白云山轻徒步',exact:true}).scrollIntoViewIfNeeded();
    await page.getByRole('heading',{name:'一起走进山野 · 白云山轻徒步',exact:true}).waitFor();
    await page.locator('.home-shortcuts [data-page=equipment]').waitFor();
    await page.screenshot({ path: '.tmp/desktop.png', fullPage: true });
    await page.locator('[data-action="activity"]').first().click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('nav [data-page="records"]').click();
    await page.locator('.trip-map-viewport.is-visible').waitFor();
    await page.locator('.trip-map-pin.is-reference').waitFor();
    await page.locator('#trip-focus [data-action="linked_reserve"]').click();
    await page.locator('#modal .picker-trigger').click();
    await page.locator('#modal [role="option"]').first().click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('[name="start"]').waitFor();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('a[data-section-link=my-equipment]').click();
    await page.locator('.loan-focus [data-action=loan_detail]').click();
    await page.locator('[data-action="cancel_reservation"]').waitFor();
    assert.equal(await page.locator('[data-action="cancel_reservation"]').count(), 1);
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('a[data-section-link=my-registrations]').click();
    await page.getByText('报名管理',{exact:true}).click();
    await page.locator('[data-action="cancel_registration"]').click();
    await page.locator('[name="reason"]').fill('浏览器验收：取消行程');
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('a[data-section-link=my-equipment]').click();
    await page.locator('.loan-history summary').click();
    await page.locator('.loan-history [data-action=loan_detail]').first().waitFor();
    assert.equal(await page.locator('[data-action="cancel_reservation"]').count(),0);
    await page.locator('nav [data-page="activities"]').click();
    await page.locator('[data-action="activity"]').first().click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
    await page.locator('nav [data-page="records"]').click();
    await page.locator('a[data-section-link=my-registrations]').click();
    await page.locator('.trip-map-viewport.is-visible').waitFor();
    await page.getByText('白云山南门周边',{exact:true}).waitFor();
    await page.locator('.trip-map-pin.is-reference').waitFor();
    await page.locator('[data-action="logout"]').click();
    await login('leader');
    await page.locator('nav [data-page="leader"]').click();
    await page.locator('[data-action="new_activity"]').click();
    for (const [name, value] of Object.entries({ title: '浏览器验收徒步', description: '测试创建、审核与发布流程', route: '入口到山顶', place: '公园入口', safety: '携带饮水，注意安全' })) {
      await page.locator(`[name="${name}"]`).fill(value);
    }
    await page.getByRole('button',{name:'运动类型（选填）',exact:true}).click();
    await page.getByRole('option',{name:'轻徒步',exact:true}).click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    const draftRow = page.locator('.operations-detail').filter({hasText:'浏览器验收徒步'});
    await draftRow.locator('[data-action=copy_activity]').click();
    assert.equal(await page.locator('[name=sport_type]').inputValue(),'hiking');
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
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
    assert.equal(await page.locator('#operations-queue-title').evaluate(node=>node===document.activeElement),true);
    await page.locator('nav [data-page="audit"]').click();
    await page.locator('.audit-plot canvas').waitFor();
    const reportRange=()=>page.locator('.audit-overview time').evaluateAll(times=>times.map(time=>time.dateTime));
    const week=await reportRange();
    assert.equal(new Date(week[1])-new Date(week[0]),7*86400000);
    const chart=await page.locator('.audit-plot canvas').evaluate(canvas=>Chart.getChart(canvas).data.datasets[0].data);
    assert.ok(chart[0]>=chart[1]);
    await page.locator('[data-action="monthly"]').press('Enter');
    await page.locator('.audit-plot canvas').waitFor();
    const month=await reportRange();
    assert.match(month[0],/-[0-9]{2}T16:00:00/);
    assert.equal(new Date(Date.parse(month[0])+8*3600000).getUTCDate(),1);
    await page.locator('[data-action="audit_query"]').click();
    await page.locator('#modal-form [type="submit"]').click();
    await page.locator('#modal').waitFor({ state: 'hidden' });
    await page.locator('#report table').waitFor();
    const auditEntry=page.locator('.audit-event summary').first();
    await auditEntry.press('Enter');
    await auditEntry.locator('..').locator('.audit-event-fields code').waitFor();
    await page.locator('nav [data-page="activities"]').click();
    await page.locator('[data-language]:visible').click();
    await page.getByRole('heading',{name:'Your strength starts here'}).waitFor();
    await page.locator('nav [data-page="admin"]').click();
    await page.locator('[data-workspace-section=people]').click();
    await page.getByRole('heading',{name:'People & permissions'}).waitFor();
    await page.locator('[data-action="manage_user"]').first().click();
    await page.getByText('Confirm administrator password',{exact:true}).waitFor();
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
    await page.locator('nav [data-page="activities"]').click();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole('heading',{name:'Your strength starts here'}).waitFor();
    await page.waitForFunction(()=>document.getAnimations().filter(animation=>animation.effect?.getTiming().iterations!==Infinity).every(animation=>animation.playState!=='running'));
    // Exercise scroll reveals before taking the full-page capture.
    for(const section of await page.locator('[data-reveal]').all()){
      await section.scrollIntoViewIfNeeded();
      await page.waitForTimeout(90);
    }
    await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
    await page.waitForTimeout(850);
    await page.screenshot({ path: '.tmp/mobile.png', fullPage: true });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth), false, 'Mobile page overflows');
    assert.equal(await page.locator('.will-reveal:not(.is-visible)').count(),0,'Scrolling must reveal every section');
    await page.emulateMedia({reducedMotion:'reduce'});
    assert.equal(await page.locator('.hero-muscle').evaluate(el=>getComputedStyle(el).animationName),'none');
    await page.locator('.khan-shortcut model-viewer').waitFor({state:'detached'});
    assert.equal(await page.locator('.khan-shortcut .khan-avatar img').isVisible(),true);
    const reduced = await browser.newPage({viewport:{width:360,height:820},reducedMotion:'reduce'});
    const runRequests=[];
    reduced.on('request',request=>{if(request.url().endsWith('/media/khan-run-sheet.webp'))runRequests.push(request);});
    try{
      await reduced.goto(`http://127.0.0.1:${port}`);
      await reduced.locator('[data-demo=user]').click();
      await reduced.locator('#auth-form button').press('Enter');
      await reduced.locator('.flow-hero').waitFor();
      assert.equal(await reduced.locator('.login-entrance').count(),0);
      assert.equal(runRequests.length,0);
    }finally{await reduced.close();}
    assert.deepEqual(errors, []);
    console.log('PASS: registration, linked reservation, cancellation cascade, activity draft/review, statistics, audit, mobile layout; no browser errors.');
    console.log('Screenshots:', resolve('.tmp/desktop.png'), resolve('.tmp/mobile.png'));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
