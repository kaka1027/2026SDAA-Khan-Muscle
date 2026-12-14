// Runs the SRS loan scenarios on a temporary database and writes report screenshots.
const {chromium} = require('../.tmp/node_modules/playwright');
const {spawn} = require('node:child_process');
const {mkdirSync, mkdtempSync, writeFileSync, renameSync} = require('node:fs');
const {join} = require('node:path');
const assert = require('node:assert/strict');

(async()=>{
  const directory = mkdtempSync(join('.tmp','loan-acceptance-'));
  const clock = join(directory,'clock');
  const output = process.argv[2] || join('docs','evidence','equipment-loans');
  mkdirSync(output,{recursive:true});
  const at = (hours,day=14)=>`2026-12-${day}T${hours}:00+08:00`;
  function setTime(hours,day){
    writeFileSync(clock+'.new',at(hours,day));
    renameSync(clock+'.new',clock);
  }
  setTime('14:00');
  const server = spawn('python',['-B','tests/loan_acceptance_server.py','0',join(directory,'demo.sqlite3'),clock],{windowsHide:true});
  let browser;
  try {
    const url = await new Promise((resolve,reject)=>{
      const timer = setTimeout(()=>reject(new Error('Fixture startup timed out')),15000);
      server.stdout.on('data',data=>{
        const match = data.toString().match(/Loan acceptance: (http:\/\/127\.0\.0\.1:\d+)/);
        if (match){clearTimeout(timer);resolve(match[1]);}
      });
      server.on('error',reject);
      server.on('exit',code=>{clearTimeout(timer);reject(new Error(`Fixture exited with ${code}`));});
    });
    browser = await chromium.launch({channel:'msedge',headless:true});
    const context = await browser.newContext({viewport:{width:1440,height:1050},reducedMotion:'reduce'});
    const page = await context.newPage();
    const browserErrors = [];
    page.on('pageerror',error=>browserErrors.push(error.message));
    const roles = new Map([[context,'user']]);
    const login = async (session,role)=>{
      const response = await session.request.post(url+'/api/login',{data:{
        account:role+'@example.test',password:'TrailDemo2026!'
      },headers:{'X-Requested-With':'TrailTogether'}});
      assert.equal(response.status(),200,await response.text());
    };
    const signIn = async (role='user')=>{
      const session = await browser.newContext();
      roles.set(session,role);
      await login(session,role);
      return session;
    };
    const user = await signIn();
    const leader = await signIn('leader');
    const admin = await signIn('admin');
    const second = await signIn('loan-second');
    await context.addCookies(await user.cookies());
    async function get(session,path){
      let response = await session.request.get(url+'/api/'+path);
      if (response.status()===401){
        await login(session,roles.get(session));
        response = await session.request.get(url+'/api/'+path);
      }
      assert.equal(response.status(),200,await response.text());
      return (await response.json()).data;
    }
    async function action(session,name,data,status=200){
      const send = ()=>session.request.post(url+'/api/commands/'+name,{data,headers:{'X-Requested-With':'TrailTogether'}});
      let response = await send();
      if(response.status()===401){
        await login(session,roles.get(session));
        response = await send();
      }
      const result = await response.json();
      assert.equal(response.status(),status,`${name}: ${JSON.stringify(result)}`);
      return result.data;
    }
    const {equipment,user:{id:borrowerId}} = await get(user,'state');
    const ids = equipment.filter(item=>item.asset.startsWith('CASE-')).map(item=>item.id);
    assert.equal(ids.length,12);
    const reserve = async (session,items,start='15:00',end='18:00',day=14,registration_id)=>(
      await action(session,'reserve',{equipment_ids:items.map(item=>ids[item-1]),start:at(start,day),end:at(end,day),registration_id})
    ).ids;
    const borrow = (id,status)=>action(leader,'borrow',{id,note:'已核验身份和实物'},status);
    const receive = (id,hours,extra={})=>action(leader,'receive_return',{id,received:at(hours),...extra});
    const finish = (id,condition='good')=>action(leader,'return',{id,condition,note:'验收记录'});
    const snapshot = session=>get(session,'state');
    const groups = async (view='active',session=user)=>(await get(session,'my-equipment?view='+view)).groups;
    const record = async (id,view='active')=>(await groups(view)).flatMap(group=>group.items).find(item=>item.id===id);
    const openPage = async()=>{
      await get(context,'my-equipment?view=active');
      if (page.url()===url+'/#my-equipment') await page.reload();
      else await page.goto(url+'/#my-equipment');
      await page.locator('.loan-focus, .loan-empty').waitFor();
    };
    const selectLoan = async id=>{
      const choice = page.locator(`[data-loan-select="${id}"]`);
      if (await choice.count()) await choice.click();
      await page.locator(`.loan-focus [data-action=loan_detail][data-id="${id}"]`).waitFor();
    };
    const shot = async name=>{
      const content = page.locator('.equipment-loans');
      await page.evaluate(()=>{document.activeElement?.blur();window.scrollTo(0,0);});
      const clip = await content.evaluate(node=>{
        const {left,top,width,height} = node.getBoundingClientRect();
        return {x:Math.floor(left),y:Math.floor(top),width:Math.floor(width),height:Math.ceil(height)};
      });
      await page.screenshot({path:join(output,name+'.png'),captureBeyondViewport:true,clip});
    };
    const history = async()=>{
      const summary = page.locator('.loan-history > summary');
      if (!(await summary.locator('..').evaluate(node=>node.open))) await summary.click();
      await page.locator('.loan-history .loan-list').waitFor();
    };

    const [onTime, late, damage] = await reserve(user,[1,2,3]);
    const [correction] = await reserve(user,[4],'15:00','17:59');
    const [timeout] = await reserve(user,[5],'15:00','16:00');
    const [edge] = await reserve(user,[6],'15:00','19:00');
    const [lastMinute] = await reserve(user,[11],'15:00','18:00');
    const [mixedOut, mixedWaiting, mixedCancelled, mixedPickup] = await reserve(user,[8,9,10,12],'16:30','18:00');
    await action(user,'cancel_reservation',{id:mixedCancelled});
    await reserve(second,[1],'18:00','19:00');
    await reserve(second,[3],'18:00','19:00');
    const [pendingPickup] = await reserve(user,[7],'19:00','20:00');
    assert.equal((await record(timeout)).pickup_deadline, at('16:00').replace('16:00:00+08:00','08:00:00+00:00'));
    await borrow(onTime,400);
    await action(user,'borrow',{id:onTime,note:'未经授权'},403);
    assert.equal((await groups('active',second)).flatMap(group=>group.items).some(item=>item.id===onTime),false);
    await openPage();
    await selectLoan(onTime);
    await shot('01-pickup');
    await page.locator('.topbar-tools .language-toggle').click();
    await page.getByText('View handover',{exact:true}).waitFor();
    await page.locator('.topbar-tools .language-toggle').click();

    setTime('15:00');
    for (const id of [onTime,late,damage,correction]) await borrow(id);
    setTime('16:00');
    await borrow(timeout,400);
    await snapshot(user);
    assert.equal((await record(timeout,'history')).cancellation_reason,'pickup_timeout');
    assert.equal((await snapshot(user)).violations.some(item=>item.object_id===timeout),false);
    assert.ok((await get(user,`availability?start=${encodeURIComponent(at('16:05'))}&end=${encodeURIComponent(at('16:45'))}`)).some(item=>item.id===ids[4]));
    setTime('16:59');
    await borrow(lastMinute);
    await borrow(mixedOut);
    await borrow(mixedWaiting);
    setTime('17:00');
    await borrow(edge,400);
    await snapshot(user);
    assert.equal((await record(edge,'history')).cancellation_reason,'pickup_timeout');
    await openPage();
    await history();
    await page.locator(`[data-action=loan_detail][data-id="${timeout}"]`).click();
    await page.locator('#modal[open]').waitFor({timeout:5000});
    assert.match(await page.locator('#modal-body').textContent(),/超时未取/);
    await page.locator('.loan-cancellation-reason').waitFor({timeout:5000});
    await page.locator('#modal').screenshot({path:join(output,'02-pickup-timeout.png')});

    setTime('17:55');
    await receive(onTime,'17:55');
    await receive(mixedWaiting,'17:55');
    setTime('18:00');
    await receive(lastMinute,'18:00');
    assert.equal((await record(lastMinute)).return_timing,'on_time');
    const waiting = await record(onTime);
    assert.equal(waiting.phase,'pending_inspection');
    assert.equal(waiting.return_timing,'on_time');
    const mixed = (await groups()).find(group=>group.items.some(item=>item.id===mixedOut));
    assert.deepEqual(mixed.counts,{borrowed:1,pending_inspection:1,cancelled:1,reserved:1});
    assert.equal(mixed.status,'pending_inspection');
    assert.equal(mixed.partial_borrowed,true);
    assert.equal(mixed.partial_cancelled,true);
    const next = (await groups('active',second)).flatMap(group=>group.items).find(item=>item.equipment_id===ids[0]);
    assert.ok(next.risk);
    await borrow(next.id,409);
    await action(second,'reserve',{equipment_ids:[ids[0]],start:at('19:00'),end:at('20:00')},409);
    await page.locator('[data-close]').click();
    await openPage();
    await selectLoan(onTime);
    await page.locator('[data-loan-phase=pending_inspection]').waitFor();
    await page.getByText('按时归还',{exact:true}).first().waitFor();
    await shot('03-pending-inspection');
    for(const width of [360,768,1440]){
      await page.setViewportSize({width,height:1050});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
      await page.locator('.loan-focus [data-action=loan_detail]').focus();
      await page.keyboard.press('Enter');
      await page.locator('#modal[open]').waitFor();
      await page.keyboard.press('Escape');
      await page.locator('#modal').waitFor({state:'hidden'});
      if(width===360) await shot('10-mobile');
    }

    setTime('18:05');
    await snapshot(user);
    await openPage();
    await page.locator('[data-loan-phase=overdue]').waitFor();
    await shot('04-overdue');
    assert.equal((await groups()).find(group=>group.items.some(item=>item.id===mixedOut)).status,'overdue');
    const correctionViolation = (await snapshot(user)).violations.find(item=>item.object_id===correction);
    assert.equal(correctionViolation.status,'effective');
    assert.ok((await snapshot(user)).restrictions.some(item=>!item.revoked));
    await action(user,'violation_detail',{id:correctionViolation.id});
    await action(user,'appeal',{id:correctionViolation.id,reason:'实际已于 17:55 交回'});
    await receive(correction,'17:55');
    const correctedState = await snapshot(user);
    assert.equal(correctedState.violations.find(item=>item.id===correctionViolation.id).status,'revoked');
    assert.ok(correctedState.restrictions.every(item=>item.revoked));
    assert.ok(correctedState.appeals.some(item=>item.violation_id===correctionViolation.id && item.status==='closed'));
    const afterCorrection = await record(correction);
    assert.equal(afterCorrection.return_timing,'on_time');

    setTime('18:10');
    await receive(late,'18:05');
    await receive(late,'18:05');
    assert.equal((await record(late)).return_timing,'late');
    const lateViolations = (await snapshot(user)).violations.filter(item=>item.kind==='overdue' && item.object_id===late);
    assert.equal(lateViolations.length,1);
    assert.equal(new Date(lateViolations[0].event_time).toISOString(),new Date(at('18:00')).toISOString());
    await action(user,'report_damage',{id:damage,reason:'握把固定处发现裂纹'});
    assert.ok((await record(damage)).damage_reported);
    assert.equal((await snapshot(user)).violations.some(item=>item.kind==='damage' && item.object_id===damage),false);
    await openPage();
    await selectLoan(damage);
    await page.getByText('已报告损坏，待核查',{exact:true}).first().waitFor();
    await shot('05-damage-reported');
    await receive(damage,'18:05');
    await receive(mixedOut,'18:05');
    assert.equal((await groups()).find(group=>group.items.some(item=>item.id===mixedOut)).status,'pending_inspection');
    await openPage();
    await selectLoan(late);
    await page.locator('[data-loan-phase=pending_inspection]').waitFor();
    await page.getByText('迟还',{exact:true}).first().waitFor();
    await shot('06-late-received');

    setTime('18:20');
    await finish(onTime);
    await finish(lastMinute);
    await finish(late);
    await finish(correction);
    await finish(mixedOut);
    await finish(mixedWaiting);
    assert.equal((await record(mixedPickup,'history')).cancellation_reason,'pickup_timeout');
    await finish(damage,'damaged');
    await finish(damage,'damaged');
    assert.equal((await snapshot(user)).equipment.find(item=>item.id===ids[2]).status,'maintenance');
    assert.ok((await groups('active',second)).flatMap(group=>group.items).find(item=>item.equipment_id===ids[2]).risk);
    const damageViolations = (await snapshot(user)).violations.filter(item=>item.kind==='damage' && item.object_id===damage);
    assert.equal(damageViolations.length,1);
    assert.equal(damageViolations[0].status,'pending');
    const historyLoan = await record(damage,'history');
    assert.equal(historyLoan.condition,'damaged');
    assert.equal(historyLoan.return_timing,'late');
    assert.equal(historyLoan.phase,'completed');
    await action(admin,'review_violation',{id:damageViolations[0].id,approve:true,reason:'领队验收记录确认损坏'});
    assert.equal((await record(damage,'history')).violations.damage.status,'effective');
    await openPage();
    await history();
    const batch = page.locator('.loan-history-batch').filter({has:page.locator(`[data-action=loan_detail][data-id="${damage}"]`)});
    await batch.locator('summary').click();
    await batch.getByText('验收发现损坏',{exact:true}).waitFor();
    await page.locator('.loan-history').getByText('逾期记录已撤销',{exact:true}).waitFor();
    await shot('07-history-results');
    await batch.locator(`[data-action=loan_detail][data-id="${damage}"]`).click();
    await page.locator('#modal-body').getByText('损坏责任已核定',{exact:true}).waitFor();
    await page.locator('#modal').screenshot({path:join(output,'08-damaged-return.png')});
    await page.locator('[data-close]').click();
    await page.locator(`.loan-history [data-action=loan_detail][data-id="${correction}"]`).click();
    await page.locator('#modal-body').getByText('逾期记录已撤销',{exact:true}).waitFor();
    await page.locator('#modal').screenshot({path:join(output,'09-corrected-return.png')});
    await page.locator('[data-close]').click();

    await action(user,'cancel_reservation',{id:pendingPickup});
    await openPage();
    await page.getByText('当前没有待取用或归还的器材',{exact:true}).waitFor();
    const activity = (await snapshot(second)).activities[0];
    const registration = await action(second,'register',{id:activity.id});
    const [linked, linkedUncollected] = (await action(second,'reserve',{
      equipment_ids:[ids[4],ids[5]],start:at('19:00'),end:activity.end,registration_id:registration.id
    })).ids;
    setTime('19:00');
    await borrow(linked);
    await action(second,'cancel_registration',{id:registration.id,reason:'验收取消联动'});
    assert.equal((await groups('active',second)).flatMap(group=>group.items).find(item=>item.id===linked).phase,'borrowed');
    const linkedBatch = (await groups('active',second)).find(group=>group.items.some(item=>item.id===linked));
    assert.equal(linkedBatch.items.find(item=>item.id===linkedUncollected).cancellation_reason,'activity_cancelled');
    const secondAccount = (await snapshot(second)).user.id;
    await action(admin,'manage_user',{id:secondAccount,role:'user',active:false,password:'TrailDemo2026!'});
    assert.equal((await snapshot(second)).user.active,0);
    assert.equal((await groups('active',second)).flatMap(group=>group.items).find(item=>item.id===linked).phase,'borrowed');
    await finish(linked);
    assert.equal((await groups('history',second)).flatMap(group=>group.items).find(item=>item.id===linked).phase,'completed');
    // Use a separate available asset and a fresh time window for group pagination.
    for(let i=0;i<21;i++){
      const start = new Date(new Date(at('20:00')).getTime()+i*120000);
      const end = new Date(start.getTime()+60000);
      await action(admin,'reserve',{equipment_ids:[ids[9]],start:start.toISOString(),end:end.toISOString()});
    }
    const firstPage = await get(admin,'my-equipment?view=active');
    const lastPage = await get(admin,'my-equipment?view=active&offset=20');
    assert.equal(firstPage.groups.length,20);
    assert.equal(firstPage.pagination.total,21);
    assert.equal(lastPage.groups.length,1);
    assert.equal(lastPage.pagination.has_more,false);
    assert.ok(firstPage.groups.every(group=>group.items.every(item=>item.user_id!==borrowerId)));
    assert.deepEqual(browserErrors,[]);
    console.log('PASS: SRS pickup boundaries, return and inspection, late/corrected returns, damage review, batch history and responsive screenshots.');
  } finally {
    await browser?.close();
    server.kill();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
