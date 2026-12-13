// Bilingual attendance/contact/handover, picker keyboard and live date regression.
const {chromium}=require('../.tmp/node_modules/playwright');
const {spawn,execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');

(async()=>{
 const port=19500+Math.floor(Math.random()*300),database=`.tmp/acceptance-ui-${port}.sqlite3`;
 const server=spawn('python',['src/app.py','--demo','--no-walkthrough','--port',String(port),'--database',database],{windowsHide:true});let browser;
 try{
  await new Promise((ok,fail)=>{const timer=setTimeout(()=>fail(Error('startup timeout')),15000);server.stdout.on('data',data=>{if(data.toString().includes('TrailTogether:')){clearTimeout(timer);ok();}});server.on('error',fail);});
  browser=await chromium.launch({channel:'msedge',headless:true});
  for(const english of [false,true]){
   const context=await browser.newContext({viewport:{width:1440,height:1000}}),page=await context.newPage();const errors=[];page.on('pageerror',error=>errors.push(error.message));
   await page.goto(`http://127.0.0.1:${port}`);
   if(english)await page.locator('.auth-tabs [data-language]').click();
   async function login(role){await page.locator(`[data-demo=${role}]`).click();await page.locator('#auth-form button').click();await page.locator('nav').waitFor();}
   async function post(path,data){const response=await context.request.post(`http://127.0.0.1:${port}/api/${path}`,{data,headers:{'X-Requested-With':'TrailTogether'}});assert.equal(response.status(),200,await response.text());return (await response.json()).data;}
   await login('user');
   const state=(await (await context.request.get(`http://127.0.0.1:${port}/api/state`)).json()).data;
   // Each language iteration gets a separate activity/asset, so no artificial cleanup.
   const aid=english?2:1,eid=english?2:1,activity=state.activities.find(a=>a.id===aid);
   const registration=await post('commands/register',{id:aid});
   const booking=await post('commands/reserve',{equipment_ids:[eid],start:activity.start,end:activity.end});
   execFileSync('python',['-c',"import sqlite3,sys,datetime;d=sqlite3.connect(sys.argv[1]);n=datetime.datetime.now(datetime.timezone.utc);f=lambda x:x.isoformat(timespec='seconds');d.execute(\"UPDATE activities SET status='running',start=?,end=? WHERE id=?\",(f(n-datetime.timedelta(hours=1)),f(n+datetime.timedelta(hours=2)),int(sys.argv[2])));d.execute('UPDATE reservations SET start=?,end=? WHERE id=?',(f(n-datetime.timedelta(minutes=1)),f(n+datetime.timedelta(hours=1)),int(sys.argv[3])));d.commit();d.close()",database,String(aid),String(booking.ids[0])]);
   await page.reload();await page.locator('nav').waitFor();
   await page.locator('nav [data-page=equipment]').click();await page.locator('[name=catalog_type]').waitFor();
   const picker=page.locator('.picker-trigger').first();await picker.click();await picker.press('End');await page.keyboard.press('Enter');await page.waitForTimeout(400);
   assert.notEqual(await page.locator('[name=catalog_type]').inputValue(),'');
   await page.locator('[data-action=logout]').click();await login('leader');await page.locator('nav [data-page=leader]').click();
   await page.locator('[data-workspace-section=activities]').click();
   await page.locator(`[data-workspace-item="activity-${aid}"]`).click();
   await page.locator(`[data-action=roster][data-id="${aid}"]`).click();
   await page.locator(`[data-action=checkin][data-id="${registration.id}"]`).click();
   await page.locator('[name=reason]').fill('Verified attendance');await page.locator('#modal-form [type=submit]').click();await page.locator('#modal').waitFor({state:'hidden'});
   await page.locator(`[data-action=roster][data-id="${aid}"]`).click();await page.locator(`[data-action=checkin][data-id="${registration.id}"]`).click();
   await page.locator('[name=status]').selectOption('registered');await page.locator('[name=reason]').fill('Mistaken identity corrected');await page.locator('#modal-form [type=submit]').click();await page.locator('#modal').waitFor({state:'hidden'});
   await page.locator(`[data-action=roster][data-id="${aid}"]`).click();await page.locator(`[data-action=view_contact][data-id="${registration.id}"]`).click();
   await page.locator('[name=reason]').fill('Meeting point coordination');await page.locator('#modal-form [type=submit]').click();await page.getByText('user@example.test',{exact:true}).waitFor();await page.locator('[data-close]').click();await page.locator('#modal').waitFor({state:'hidden'});
   await page.locator('[data-workspace-section=handover]').click();
   await page.locator(`[data-workspace-item="handover-${booking.ids[0]}"]`).click();
   await page.locator(`[data-action=borrow][data-id="${booking.ids[0]}"]`).click();await page.locator('[name=note]').fill('Asset and identity checked');await page.locator('#modal-form [type=submit]').click();await page.locator('#modal').waitFor({state:'hidden'});
   await page.locator(`[data-action=receive_return][data-id="${booking.ids[0]}"]`).click();
   await page.locator('#modal-form [type=submit]').click();await page.locator('#modal').waitFor({state:'hidden'});
   await page.locator('.operations-detail [aria-label="交接进度"], .operations-detail [aria-label="Handover progress"]').waitFor();
   await page.locator(`[data-action=return][data-id="${booking.ids[0]}"]`).click();await page.locator('[name=note]').fill('Clean, intact and accepted');await page.locator('#modal-form [type=submit]').click();await page.locator('#modal').waitFor({state:'hidden'});
   // Language changes must preserve an in-progress form while dates update.
   await page.locator('[data-action=new_activity]').click();await page.locator('[name=title]').fill('Preserved draft input');await page.locator('#modal [data-language]').click();assert.equal(await page.locator('[name=title]').inputValue(),'Preserved draft input');await page.locator('[data-close]').click();await page.locator('#modal').waitFor({state:'hidden'});
   const dates=await page.locator('time[data-date]').evaluateAll(elements=>elements.every(el=>el.textContent===new Intl.DateTimeFormat(document.documentElement.lang,{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(el.dateTime))));assert.equal(dates,true);
   await page.locator('[data-action=logout]').click();await login('admin');await page.locator('nav [data-page=audit]').click();await page.locator('[data-action=audit_query]').click();await page.locator('#modal-form [type=submit]').click();await page.locator('#report table').waitFor();
   assert.ok(await page.locator('#report tbody tr').count()>0);assert.deepEqual(errors,[]);
   await page.screenshot({path:`.tmp/acceptance-${english?'en':'zh'}.png`,fullPage:true});await context.close();
  }
  console.log('PASS: both languages, attendance/revoke, scoped contact, borrow/return, picker keyboard, live dates, form preservation and admin audit.');
 }finally{await browser?.close();server.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
