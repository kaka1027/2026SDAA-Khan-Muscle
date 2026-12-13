const {chromium}=require('../.tmp/node_modules/playwright');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
(async()=>{
 const port=19900+Math.floor(Math.random()*100);
 const server=spawn('python',['src/app.py','--demo','--port',String(port),'--database',`.tmp/theme-test-${port}.sqlite3`],{windowsHide:true});let browser;
 try{
  await new Promise((ok,fail)=>{const timer=setTimeout(()=>fail(Error('startup')),15000);server.stdout.on('data',data=>{if(data.toString().includes('TrailTogether:')){clearTimeout(timer);ok();}});});
  browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.goto(`http://127.0.0.1:${port}`);
  await page.locator('[name=account]').fill('keep@example.test');await page.locator('.auth-tabs [data-theme-toggle]').click();
  assert.equal(await page.locator('html').getAttribute('data-theme'),'light');assert.equal(await page.locator('[name=account]').inputValue(),'keep@example.test');
  await page.reload();assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
  await page.locator('[data-demo=user]').click();await page.locator('#auth-form button').click();await page.locator('nav').waitFor();
  for(const mode of ['light','dark']){
   if(await page.locator('html').getAttribute('data-theme')!==mode)await page.locator('.topbar-tools [data-theme-toggle]').click();
   await page.locator('nav [data-page=activities]').click();await page.waitForFunction(()=>document.querySelectorAll('.momentum-card').length===4);
   assert.equal(await page.locator('.momentum-card').count(),4);
   assert.equal(await page.locator('.momentum-card').evaluateAll(cards=>cards.every(card=>card.tagName==='BUTTON'&&card.getAttribute('aria-label'))),true);
   await page.screenshot({path:`.tmp/${mode}-momentum.png`,fullPage:true});
   for(const route of ['equipment','coach','records','messages']){
    await page.locator(`nav [data-page=${route}]`).click();await page.waitForTimeout(550);await page.screenshot({path:`.tmp/${mode}-${route}.png`,fullPage:true});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   }
   await page.locator('nav [data-page=equipment]').click();await page.locator('[data-action=reserve]').first().click();
   const value=await page.locator('[name=equipment_choice]').inputValue();await page.locator('#modal [data-theme-toggle]').click();assert.equal(await page.locator('[name=equipment_choice]').inputValue(),value);
   await page.locator('#modal [data-theme-toggle]').click();await page.locator('[data-close]').click();await page.locator('#modal').waitFor({state:'hidden'});
  }
  await page.locator('nav [data-page=activities]').click();
  await page.locator('[data-momentum-route=activities]').click();await page.waitForFunction(()=>location.hash==='#sessions');
  await page.locator('[data-momentum-route=gear]').click();await page.waitForFunction(()=>location.hash==='#gear');
  await page.locator('[data-momentum-route=registrations]').click();await page.locator('#my-registrations').waitFor();
  await page.locator('nav [data-page=activities]').click();await page.locator('[data-momentum-route=reservations]').waitFor();
  await page.locator('[data-momentum-route=reservations]').click();await page.locator('#my-equipment').waitFor();
  await page.setViewportSize({width:390,height:844});
  await page.locator('.home-brand').click();
  await page.locator('#sessions-title').waitFor();
  await page.waitForFunction(()=>ScrollTrigger.getAll().some(trigger=>trigger.vars.scrub));
  assert.equal(await page.locator('#sessions-title').evaluate(title=>title.getBoundingClientRect().bottom<=innerHeight),true,'The activity heading should peek into the first mobile viewport');
  await page.waitForFunction(()=>getComputedStyle(document.querySelector('.hero-muscle')).opacity==='1');
  await page.screenshot({path:'.tmp/home-mobile-hero.png'});
  await page.evaluate(()=>window.scrollTo(0,Math.round(document.querySelector('.flow-hero').offsetHeight/2)));
  await page.waitForFunction(()=>ScrollTrigger.getAll().some(trigger=>trigger.vars.scrub&&trigger.progress>.3&&trigger.progress<.7));
  assert.notEqual(await page.locator('.hero-scene').evaluate(scene=>getComputedStyle(scene).transform),'none');
  assert.notEqual(await page.locator('.motion-band > div').evaluate(track=>getComputedStyle(track).transform),'none');
  await page.evaluate(()=>window.scrollTo(0,0));
  await page.waitForFunction(()=>ScrollTrigger.getAll().every(trigger=>!trigger.vars.scrub||trigger.progress===0));

  await page.locator('.hero-actions [data-section-link=sessions]').focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(()=>{
   const search=document.querySelector('#search').getBoundingClientRect();
   return location.hash==='#sessions'&&search.top>document.querySelector('.topbar').offsetHeight&&search.bottom<innerHeight;
  });
  assert.equal(await page.locator('#sessions-title').evaluate(title=>title===document.activeElement),true);
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('#search').evaluate(input=>input===document.activeElement),true);
  await page.locator('#search').fill('Baiyun');
  assert.equal(await page.locator('.activity-card').count(),1);
  await page.locator('[data-filter="进阶"]').click();
  assert.equal(await page.locator('[data-filter="进阶"]').getAttribute('aria-pressed'),'true');
  await page.locator('#activity-results .empty').waitFor();
  await page.locator('#search').clear();
  await page.locator('[data-filter="全部"]').click();
  await page.locator('.activity-card button').first().click();
  await page.locator('#modal').waitFor();
  await page.locator('[data-close]').click();
  await page.locator('#modal').waitFor({state:'hidden'});
  await page.locator('.topbar-tools [data-theme-toggle]').click();
  await page.locator('nav [data-section-link=sessions]').click();
  await page.waitForFunction(()=>document.querySelector('#sessions').getBoundingClientRect().top>=document.querySelector('.topbar').offsetHeight);
  await page.screenshot({path:'.tmp/home-mobile-activities.png'});
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.waitForFunction(()=>ScrollTrigger.getAll().length===0);
  assert.equal(await page.locator('.motion-band > div').evaluate(track=>getComputedStyle(track).transform),'none');
  await page.reload();
  await page.locator('#sessions-title').waitFor();
  assert.equal(await page.locator('#sessions-title').evaluate(title=>title===document.activeElement),true);
  assert.equal(await page.locator('.hero-muscle').evaluate(art=>getComputedStyle(art).animationName),'none');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);await page.screenshot({path:'.tmp/light-mobile.png',fullPage:true});
  assert.deepEqual(errors,[]);console.log('PASS: themes, forms, mobile scroll reversal, keyboard jump, filters, activity details and reduced motion.');
 }finally{await browser?.close();server.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
