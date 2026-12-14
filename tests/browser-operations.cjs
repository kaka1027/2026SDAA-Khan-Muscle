// Compare the four workspaces and verify their interactions on an isolated account set.
const {chromium}=require('../.tmp/node_modules/playwright');
const {spawn}=require('node:child_process');
const {mkdirSync,mkdtempSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');

const pages=[
  {id:'leader',role:'leader',title:'Leader workspace'},
  {id:'admin',role:'admin',title:'Admin console'},
  {id:'audit',role:'admin',title:'Audit & statistics'},
  {id:'messages',role:'user',title:'Messages & standing'},
];
const viewports={desktop:{width:1440,height:1000},tablet:{width:768,height:900},mobile:{width:360,height:820}};
const timestamp=new Date('2026-12-16T14:00:00+08:00');
const baseline=process.argv[2];
const output=process.argv[3]||join('.tmp','operations-design-final');
mkdirSync(output,{recursive:true});

async function withServer(source,run){
  const dir=mkdtempSync(join('.tmp','operations-ui-'));
  const server=spawn('python',['-B','tests/operations_acceptance_server.py',source,join(dir,'fixture.sqlite3')],{windowsHide:true});
  try{
    const url=await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('Operations fixture startup timed out')),15000);
      server.stdout.on('data',data=>{
        const match=String(data).match(/Operations acceptance: (http:\/\/127\.0\.0\.1:\d+)/);
        if(match){clearTimeout(timer);resolve(match[1]);}
      });
      server.stderr.on('data',data=>process.stderr.write(data));
      server.once('error',error=>{clearTimeout(timer);reject(error);});
      server.once('exit',code=>{clearTimeout(timer);reject(new Error(`Operations fixture exited with ${code}`));});
    });
    await run(url);
  }finally{server.kill();}
}

async function open(browser,url,item,size,english=false){
  const context=await browser.newContext({viewport:viewports[size],isMobile:size==='mobile',hasTouch:size==='mobile',reducedMotion:'reduce'});
  const errors=[];
  const page=await context.newPage();
  page.on('pageerror',error=>errors.push(error.message));
  await page.clock.setFixedTime(timestamp);
  await page.addInitScript(english=>localStorage.setItem('trail-language',english?'en':'zh-CN'),english);
  const response=await context.request.post(url+'/api/login',{
    data:{account:item.role+'@example.test',password:'TrailDemo2026!'},headers:{'X-Requested-With':'TrailTogether'}
  });
  assert.equal(response.status(),200);
  await page.goto(url);
  await page.locator(`[data-page=${item.id}]`).click();
  return {page,context,errors};
}

async function verifyWorkspacePhoto(page,size,key,asset){
  const row=page.locator(`[data-workspace-item="${key}"]`);
  await (size==='mobile'?row.tap():row.press('Enter'));
  const photo=page.locator('.operations-detail-with-photo img');
  await photo.waitFor();
  assert.equal(await photo.getAttribute('src'),`/media/${asset}.webp`);
  await photo.evaluate(img=>img.decode());
  assert.equal(await photo.evaluate(img=>getComputedStyle(img).maskImage.includes('linear-gradient')),true);
}

async function verifyLeader(page,size,english){
  const rows=page.locator('[data-workspace-item^=handover-]');
  assert.ok(await rows.count()>=3);
  const first=rows.first();
  const key=await first.getAttribute('data-workspace-item');
  await (size==='mobile'?first.tap():first.press('Enter'));
  await page.locator('.operations-detail [data-action=receive_return]').waitFor();
  if(size==='mobile')await page.screenshot({path:join(output,'leader-mobile-handover.png')});
  if(english)assert.equal(await page.locator('#operations-queue-title').textContent(),'Handover queue');
  if(size==='mobile'){
    await page.locator('[data-workspace-back]').tap();
    assert.equal(await page.locator(`[data-workspace-item="${key}"]`).evaluate(node=>node===document.activeElement),true);
  }
  await page.locator('[data-handover-filter=overdue]').press('Enter');
  assert.equal(await rows.count(),1);
  await page.locator('[data-handover-filter=history]').press('Enter');
  await page.locator('[data-workspace-item^=handover-]').first().waitFor();
  await page.locator('[data-handover-filter=all]').click();
  assert.equal(await page.locator('.operations-detail [data-action=borrow]').count(),0,'Overdue rows use return handling');
  await page.locator('[data-workspace-section=activities]').click();
  await verifyWorkspacePhoto(page,size,'activity-1','activity-baiyun');
  if(size!=='tablet')await page.screenshot({path:join(output,`leader-${size}-activity-photo.png`)});
  if(size==='mobile')await page.locator('[data-workspace-back]').tap();
  await verifyWorkspacePhoto(page,size,'activity-2','activity-central-lake');
  await page.locator('[data-workspace-section=assets]').click();
  await verifyWorkspacePhoto(page,size,'asset-1','equipment-poles-light');
  if(size!=='tablet')await page.screenshot({path:join(output,`leader-${size}-equipment-photo.png`)});
  if(size==='mobile')await page.locator('[data-workspace-back]').tap();
  await verifyWorkspacePhoto(page,size,'asset-2','equipment-backpack');
}

async function verifyAdmin(page,size,english){
  const review=page.locator('[data-workspace-item^=review_equipment_revision-]').first();
  await (size==='mobile'?review.tap():review.press('Enter'));
  const compare=page.locator('.operations-compare');
  await compare.waitFor();
  const cells=await compare.locator('tbody td').allTextContents();
  assert.deepEqual(cells,[english?'Baiyun Mountain South Gate equipment handover point':'白云山南门装备交接点',
    '白云山南门游客中心 · 器材服务台']);
  if(size==='mobile')await page.screenshot({path:join(output,'admin-mobile-review.png')});
  await page.locator('.operations-detail [data-action=review_equipment_revision]').click();
  await page.locator('#modal').waitFor();
  await page.locator('[data-close]').click();
  await page.locator('#modal').waitFor({state:'hidden'});
  if(size==='mobile')await page.locator('[data-workspace-back]').tap();
  await page.locator('[data-workspace-section=exceptions]').press('Enter');
  assert.equal(await page.locator('[data-workspace-section=exceptions]').getAttribute('aria-pressed'),'true');
  await page.locator('[data-workspace-section=dispatch]').press('Enter');
  const tools=page.locator('.dispatch-tools li');
  assert.equal(await tools.count(),4);
  if(english)assert.equal(await tools.first().locator('h3').textContent(),'Change the responsible leader');
  if(size!=='tablet')await page.screenshot({path:join(output,`admin-${size}-dispatch-tools.png`)});
  for(const [action,field] of [
    ['transfer','[name=owner_id]'],
    ['set_independent_limit','[name=hours]'],
    ['equipment_locks','[data-action=lock_equipment]'],
    ['course_review','[data-action=record_course_review]']
  ]){
    const trigger=tools.locator(`[data-action=${action}]`);
    const descriptionId=await trigger.getAttribute('aria-describedby');
    assert.ok((await page.locator(`#${descriptionId}`).textContent()).trim());
    await trigger.press('Enter');
    await page.locator(`#modal ${field}`).first().waitFor();
    await page.locator('[data-close]').click();
    await page.locator('#modal').waitFor({state:'hidden'});
  }
  await verifyWorkspacePhoto(page,size,'cancel_activity-1','activity-baiyun');
  if(size!=='tablet')await page.screenshot({path:join(output,`admin-${size}-dispatch-photo.png`)});
}

async function verifyAudit(page,size){
  const canvas=page.locator('.audit-plot canvas');
  await canvas.waitFor();
  assert.deepEqual(await canvas.evaluate(node=>Chart.getChart(node).data.datasets[0].data),[4,2]);
  await page.locator('[data-action=monthly]').press('Enter');
  await page.locator('#report[aria-busy=false] .audit-plot canvas').waitFor();
  const dates=await page.locator('.audit-overview time').evaluateAll(times=>times.map(time=>time.dateTime));
  assert.equal(dates[0],'2026-11-30T16:00:00.000Z');
  assert.equal(dates[1],'2026-12-31T16:00:00.000Z');
  await page.locator('[data-action=audit_log]').click();
  const entries=page.locator('.audit-event');
  await entries.first().waitFor();
  assert.equal(await entries.count(),100);
  await entries.first().locator('summary').press('Enter');
  assert.deepEqual(await entries.first().locator('.audit-change pre').allTextContents(),['"published"','"running"']);
  if(size==='mobile')await page.screenshot({path:join(output,'audit-mobile-event.png')});
  await page.locator('[data-action=audit_next]').click();
  await page.locator('#report[aria-busy=false] .audit-event').first().waitFor();
  assert.ok(await entries.count()<100);
  await page.locator('[data-action=audit_query]').click();
  await page.locator('#modal [name=actor_id]').fill('99999');
  await page.locator('#modal [type=submit]').click();
  await page.locator('#report .empty').waitFor();
  await page.locator('[data-action=audit_clear]').click();
  await entries.first().waitFor();
}

async function verifyMessages(page,size){
  const important=page.locator('.inbox-item.is-unread').first();
  await page.locator('.inbox-priority').waitFor();
  assert.equal(await page.locator('.inbox-detail:visible').count(),0);
  await (size==='mobile'?important.tap():important.press('Enter'));
  const detail=page.locator('.inbox-detail:visible');
  await detail.waitFor();
  assert.equal(await detail.count(),1);
  assert.equal(await important.getAttribute('aria-expanded'),'true');
  assert.equal(await detail.getAttribute('id'),await important.getAttribute('aria-controls'));
  if(size!=='tablet')await page.screenshot({path:join(output,`messages-${size}-expanded.png`)});
  const second=page.locator('.inbox-item.is-unread').nth(1);
  await second.press('Enter');
  assert.equal(await important.getAttribute('aria-expanded'),'false');
  assert.equal(await second.getAttribute('aria-expanded'),'true');
  assert.equal(await detail.count(),1);
  await important.press('Enter');
  await page.locator('[data-action=message_credit]').click();
  await page.locator('.credit-standing.is-restricted').waitFor();
  await page.locator('.credit-note').first().waitFor();
  if(size==='mobile')await page.screenshot({path:join(output,'messages-mobile-credit.png')});
  await page.locator('[data-message-section=inbox]').press('Enter');
  await important.waitFor();
  assert.equal(await page.locator('.inbox-detail:visible').count(),0);
}

(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try{
    if(baseline && baseline!=='-')await withServer(baseline,async url=>{
      for(const item of pages)for(const size of ['desktop','mobile']){
        const {page,context,errors}=await open(browser,url,item,size);
        try{
          if(item.id==='audit'){
            const weekly = page.locator('[data-action=weekly]');
            if (await weekly.getAttribute('aria-pressed')!=='true') await weekly.click();
            await page.locator('#report .stat, #report .audit-plot canvas').first().waitFor();
          }
          await page.screenshot({path:join(output,`${item.id}-${size}-before.png`)});
          assert.deepEqual(errors,[]);
        }finally{await context.close();}
      }
    });
    await withServer('.',async url=>{
      for(const item of pages)for(const size of Object.keys(viewports)){
        const english=size==='tablet';
        const {page,context,errors}=await open(browser,url,item,size,english);
        try{
          await page.locator('#content h1').waitFor();
          if(english){
            await page.getByRole('heading',{name:item.title,exact:true}).waitFor();
            await page.locator('.topbar-tools [data-theme-toggle]').click();
            assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
          }
          if(item.id==='audit')await page.locator('.audit-plot canvas').waitFor();
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`${item.id} ${size}`);
          if(!english)await page.screenshot({path:join(output,`${item.id}-${size}-after.png`)});
          await {leader:verifyLeader,admin:verifyAdmin,audit:verifyAudit,messages:verifyMessages}[item.id](page,size,english);
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`${item.id} ${size} after interaction`);
          assert.deepEqual(errors,[]);
        }finally{await context.close();}
      }
    });
    console.log('PASS: all four operations views, Chinese and English, dark and light, reduced motion, keyboard and touch at 360/768/1440.');
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
