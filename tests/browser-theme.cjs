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
  await page.setViewportSize({width:390,height:844});await page.locator('.topbar-tools [data-theme-toggle]').click();await page.waitForTimeout(300);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);await page.screenshot({path:'.tmp/light-mobile.png',fullPage:true});
  assert.deepEqual(errors,[]);console.log('PASS: light/dark, persistence, form preservation, four pages, modal and mobile.');
 }finally{await browser?.close();server.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
