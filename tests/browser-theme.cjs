const {chromium}=require('../.tmp/node_modules/playwright');
const {spawn,execFileSync}=require('node:child_process');
const {mkdtempSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const port=19900+Math.floor(Math.random()*100);
 const database=join(mkdtempSync(join('.tmp','theme-')),'demo.sqlite3');
 const server=spawn('python',['src/app.py','--demo','--port',String(port),'--database',database],{windowsHide:true});let browser;
 try{
  await new Promise((ok,fail)=>{const timer=setTimeout(()=>fail(Error('startup')),15000);server.stdout.on('data',data=>{if(data.toString().includes('TrailTogether:')){clearTimeout(timer);ok();}});});
  browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/vendor/maplibre-gl-csp.js',async route=>{
   const response=await route.fetch();
   const source=await response.text();
   await route.fulfill({response,body:source+`
    const originalFlyTo = maplibregl.Map.prototype.flyTo;
    const originalJumpTo = maplibregl.Map.prototype.jumpTo;
    maplibregl.Map.prototype.flyTo = function(...args){ window.testTripMap=this; return originalFlyTo.apply(this,args); };
    maplibregl.Map.prototype.jumpTo = function(...args){ window.testTripMap=this; return originalJumpTo.apply(this,args); };
   `});
  });
  await page.goto(`http://127.0.0.1:${port}`);
  await page.locator('[name=account]').fill('keep@example.test');await page.locator('.auth-tabs [data-theme-toggle]').click();
  assert.equal(await page.locator('html').getAttribute('data-theme'),'light');assert.equal(await page.locator('[name=account]').inputValue(),'keep@example.test');
  await page.reload();assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
  await page.locator('[data-demo=user]').click();await page.locator('#auth-form button').click();await page.locator('nav').waitFor();
  const equipmentNav=page.locator('nav [data-page=equipment]');
  const khanMenuItem=page.locator('#equipment-nav-menu [data-page=coach]');
  const messages=page.getByRole('button',{name:'消息与信用',exact:true});
  const navWidths=target=>target.locator('.main-nav-items').evaluate(node=>Array.from(node.children,item=>item.getBoundingClientRect().width));
  const assertEqualNavWidths=async target=>{
   const widths=await navWidths(target);
   assert.ok(widths.length>1 && Math.max(...widths)-Math.min(...widths)<1,`Nav widths: ${widths}`);
  };
  assert.equal(await page.locator('nav [data-page=messages]').count(),0);
  assert.equal(await page.locator('.main-nav-items > [data-page=coach]').count(),0);
  assert.equal(await page.locator('.equipment-nav > button').count(),1);
  await assertEqualNavWidths(page);
  assert.equal(await page.locator('.topbar-tools .language-toggle + .message-shortcut svg').count(),1);
  await equipmentNav.hover();
  await khanMenuItem.waitFor();
  const menuBounds=await khanMenuItem.boundingBox();
  await page.mouse.move(menuBounds.x+menuBounds.width/2,menuBounds.y+menuBounds.height/2,{steps:8});
  await khanMenuItem.click();
  await page.locator('#guide-title').waitFor();
  assert.equal(await equipmentNav.evaluate(button=>button.classList.contains('active')),true);
  await page.getByRole('button',{name:'返回健身器材',exact:true}).click();
  await page.locator('#equipment-title').waitFor();
  await page.mouse.move(0,0);
  await page.locator('nav [data-page=activities]').focus();
  await page.keyboard.press('Tab');
  assert.equal(await equipmentNav.evaluate(button=>button===document.activeElement),true);
  await khanMenuItem.waitFor();
  await page.keyboard.press('Tab');
  assert.equal(await khanMenuItem.evaluate(button=>button===document.activeElement),true);
  await page.keyboard.press('Escape');
  assert.equal(await equipmentNav.getAttribute('aria-expanded'),'false');
  assert.equal(await equipmentNav.evaluate(button=>button===document.activeElement),true);
  await page.keyboard.press('ArrowDown');
  assert.equal(await khanMenuItem.evaluate(button=>button===document.activeElement),true);
  await page.locator('#equipment-title').click();
  await khanMenuItem.waitFor({state:'hidden'});
  await equipmentNav.hover();
  await khanMenuItem.waitFor();
  const navPreviewHeight=await khanMenuItem.evaluate(button=>Math.ceil(button.getBoundingClientRect().bottom+18));
  await page.screenshot({path:'.tmp/khan-nav-desktop.png',clip:{x:0,y:0,width:page.viewportSize().width,height:navPreviewHeight}});
  await messages.click();
  await page.locator('.inbox-list').waitFor();
  const equipmentCard=page.locator('.equipment-shortcut-card');
  const khanCard=page.locator('.khan-shortcut');
  const verifyKhanScroll=async target=>{
   const card=target.locator('.khan-shortcut');
   const offsets=[];
   for(const progress of [.2,.8,.2,.8]){
    await card.evaluate((element,progress)=>{
     const trigger=ScrollTrigger.getAll().find(item=>item.trigger===element);
     window.scrollTo({top:trigger.start+(trigger.end-trigger.start)*progress,behavior:'instant'});
    },progress);
    await target.waitForFunction(progress=>{
     const element=document.querySelector('.khan-shortcut');
     const trigger=ScrollTrigger.getAll().find(item=>item.trigger===element);
     return Math.abs(trigger.progress-progress)<.03;
    },progress);
    offsets.push(await card.evaluate(element=>{
     const {m41,m42}=new DOMMatrix(getComputedStyle(element).transform);
     return {x:m41,y:m42, equipmentX:element.parentElement.getBoundingClientRect().left};
    }));
   }
   assert.ok(offsets[1].x-offsets[0].x>4,`Khan should follow scrolling to the right: ${JSON.stringify(offsets)}`);
   assert.ok(Math.abs(offsets[2].x-offsets[0].x)<1,'Khan should slide back when scrolling up');
   assert.ok(Math.abs(offsets[3].x-offsets[1].x)<1,'Khan should repeat the movement on the next pass');
   assert.ok(offsets.every(offset=>offset.y===0 && offset.equipmentX===offsets[0].equipmentX));
  };
  for(const mode of ['light','dark']){
   if(await page.locator('html').getAttribute('data-theme')!==mode)await page.locator('.topbar-tools [data-theme-toggle]').click();
   await page.locator('nav [data-page=activities]').click();await page.locator('#sessions-title').waitFor();
   assert.deepEqual(await page.locator('#content > section').evaluateAll(nodes=>nodes.map(node=>node.id)),['top','sessions']);
   assert.equal(await page.locator('.home-shortcuts button').count(),2);
   assert.equal(await page.locator('#sessions + .home-shortcuts').count(),1);
   assert.equal(await page.locator('.equipment-shortcut-card').evaluate(card=>card.children[0].offsetTop===card.children[1].offsetTop),true);
   assert.equal(await page.locator('#home-equipment-copy').textContent(),'出发前请提前备好所需器材。我们提供共享器材借用服务，您可先查询可借用器材清单、熟悉使用规范，再预约合适的取件与归还时间。');
   assert.equal(await equipmentCard.evaluate(card=>{
    const equipment=card.querySelector('.equipment-shortcut');
    const khan=card.querySelector('.khan-shortcut');
    return getComputedStyle(equipment).borderTopWidth==='0px' && getComputedStyle(khan).borderTopWidth==='1px'
      && !equipment.closest('button') && !khan.parentElement.closest('button');
   }),true);
   await verifyKhanScroll(page);
   await equipmentCard.screenshot({path:`.tmp/khan-home-${mode}.png`});
   await page.screenshot({path:`.tmp/${mode}-home.png`,fullPage:true});
   for(const [route,entry] of [['equipment',equipmentNav],['coach',page.getByRole('button',{name:'找 Khan',exact:true})],['records',page.locator('nav [data-page=records]')],['messages',messages]]){
    await entry.click();await page.waitForTimeout(550);
    if(route==='equipment'){
     const photos=page.locator('.equipment-photo img');
     assert.deepEqual(await photos.evaluateAll(images=>images.map(image=>image.getAttribute('src'))),
      ['poles-light','backpack','headlamp','poles-carbon','dumbbell','mat','band'].map(name=>`/media/equipment-${name}.webp`));
     await photos.last().scrollIntoViewIfNeeded();
     await page.waitForFunction(()=>Array.from(document.querySelectorAll('.equipment-photo img')).every(image=>image.naturalWidth===700));
     assert.match(await photos.first().evaluate(image=>getComputedStyle(image).maskImage),/^linear-gradient\(to left,/);
    }
    if(mode==='dark' && route==='records'){
     const map=page.locator('.trip-map-viewport');
     await map.locator('canvas').waitFor();
     await page.locator('.trip-map-viewport.is-visible').waitFor();
     const center=()=>page.evaluate(()=>window.testTripMap.getCenter().toArray());
     const moveMap=async(name,expected)=>{
      await page.getByRole('button',{name:new RegExp(name)}).click();
      await page.waitForFunction(()=>window.testTripMap.isMoving());
      await page.waitForFunction(endpoint=>{
       const map=window.testTripMap, view=map.getCenter();
       return !map.isMoving() && Math.abs(view.lng-endpoint[0])<.00005 && Math.abs(view.lat-endpoint[1])<.00005;
      },expected);
     };
     await moveMap('湖畔健走',[113.3917956,23.0534493]);
     await map.locator('.trip-map-pin:not(.is-reference)').waitFor();
     await moveMap('南门森林徒步',[113.3776017,23.1784195]);
     await moveMap('山脚热身徒步',[113.2901258,23.1587116]);
     await page.locator('.trip-overview').screenshot({path:'.tmp/trip-map-desktop.png'});
     await page.getByRole('button',{name:/全身基础训练/}).click();
     await page.getByText('地图位置待确认',{exact:true}).waitFor();
     assert.equal(await map.evaluate(node=>node.inert),true);
     await page.emulateMedia({reducedMotion:'reduce'});
     await page.getByRole('button',{name:/湖畔健走/}).click();
     assert.equal(await page.evaluate(()=>window.testTripMap.isMoving()),false);
     assert.ok(Math.abs((await center())[0]-113.3917956)<.00005);
     await page.emulateMedia({reducedMotion:'no-preference'});
    }
    await page.screenshot({path:`.tmp/${mode}-${route}.png`,fullPage:true});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   }
   await page.locator('nav [data-page=equipment]').click();await page.locator('[data-action=reserve]').first().click();
   const value=await page.locator('[name=equipment_choice]').inputValue();await page.locator('#modal [data-theme-toggle]').click();assert.equal(await page.locator('[name=equipment_choice]').inputValue(),value);
   await page.locator('#modal [data-theme-toggle]').click();await page.locator('[data-close]').click();await page.locator('#modal').waitFor({state:'hidden'});
  }
  await page.locator('nav [data-page=activities]').click();
  const shortcut=page.locator('.home-shortcuts [data-page=equipment]');
  await shortcut.scrollIntoViewIfNeeded();
  await shortcut.focus();
  await page.keyboard.press('Tab');
  assert.equal(await khanCard.evaluate(card=>card===document.activeElement),true);
  await page.keyboard.press('Shift+Tab');
  assert.equal(await shortcut.evaluate(button=>button===document.activeElement),true);
  const titleBounds=await page.locator('#home-equipment-title').boundingBox();
  await page.mouse.click(titleBounds.x+titleBounds.width/2,titleBounds.y+titleBounds.height/2);
  await page.locator('#equipment-title').waitFor();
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
  assert.equal(await page.locator('.activity-card').count(),2);
  const placePhoto = page.locator('.activity-photo img').first();
  assert.equal(await placePhoto.getAttribute('src'),'/media/activity-baiyun.webp');
  await page.waitForFunction(()=>document.querySelector('.activity-photo img')?.naturalWidth>0);
  assert.match(await placePhoto.evaluate(img=>getComputedStyle(img).maskImage),/^linear-gradient/);
  await page.locator('[data-filter="进阶"]').click();
  assert.equal(await page.locator('[data-filter="进阶"]').getAttribute('aria-pressed'),'true');
  await page.locator('#activity-results .empty').waitFor();
  assert.equal(await page.locator('#sessions + .home-shortcuts').count(),1);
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
  assert.equal(await khanCard.evaluate(card=>getComputedStyle(card).transform),'none');
  await page.reload();
  await page.locator('#sessions-title').waitFor();
  assert.equal(await page.locator('#sessions-title').evaluate(title=>title===document.activeElement),true);
  assert.equal(await page.locator('.hero-muscle').evaluate(art=>getComputedStyle(art).animationName),'none');
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);await page.screenshot({path:'.tmp/light-mobile.png',fullPage:true});

  execFileSync('python',['-c',`
import sqlite3, sys
with sqlite3.connect(sys.argv[1]) as db:
    db.execute('UPDATE activities SET sport_type=NULL WHERE id=2')
    statement = """INSERT INTO equipment(owner_id,asset,name,type,description,place,available_from,available_to,status)
                   SELECT owner_id,?,?,?,description,place,available_from,available_to,status FROM equipment WHERE id=1"""
    db.executemany(statement, [(f'PAGING-{i}', '备用背包', '背包') for i in range(51)])
    db.execute(statement, ('PAGING-BAND', '分页测试弹力带', '弹力带'))
    db.execute("UPDATE equipment SET status='maintenance' WHERE asset='DEMO-BAND-01'")
`,database]);
  await page.reload();
  await page.locator('[data-action=activity][data-id="2"]').click();
  await page.locator('[data-action=activity_guide]').click();
  await page.locator('.guide-activity').waitFor();
  assert.equal(await page.locator('[data-guide-sport][aria-pressed=true]').count(),0);
  assert.equal(await page.locator('.sport-card').evaluateAll(cards=>cards.every(card=>getComputedStyle(card).transform==='none')),true);
  assert.equal(await page.locator('[data-guide-pan="-1"]').isDisabled(),true);
  for(let step=0;step<3;step++){
   const target=await page.locator('.sport-deck').evaluate((deck,index)=>{
    const card=deck.querySelectorAll('.sport-card')[index];
    return Math.min(card.offsetLeft-parseFloat(getComputedStyle(deck).paddingLeft),deck.scrollWidth-deck.clientWidth);
   },step+1);
   await page.locator('[data-guide-pan="1"]').click();
   await page.waitForFunction(left=>Math.abs(document.querySelector('.sport-deck').scrollLeft-left)<4,target);
  }
  await page.locator('[data-guide-pan="1"]:disabled').waitFor();
  await page.locator('[data-guide-pan="-1"]').click();
  await page.locator('[data-guide-pan="1"]:enabled').waitFor();
  await page.locator('[data-guide-sport=strength]').click();
  await page.locator('[data-guide-sport=strength][aria-pressed=true]').waitFor();
  assert.equal(await page.locator('.sport-guide-cover .sport-cover').evaluate(cover=>Flip.isFlipping(cover)),false);
  await page.screenshot({path:'.tmp/sport-guide-mobile.png',fullPage:true});
  await page.locator('[data-catalog-type="弹力带"]').click();
  await page.getByText('当前已加载的器材没有匹配项。可以继续加载。',{exact:true}).waitFor();
  await page.locator('[data-collection=equipment]').click();
  await page.getByRole('heading',{name:'分页测试弹力带',exact:true}).waitFor();
  assert.equal(await page.locator('[name=catalog_type]').inputValue(),'弹力带');
  const mobileEquipment=page.locator('.equipment-card').filter({hasText:'分页测试弹力带'});
  assert.equal(await mobileEquipment.locator('img').getAttribute('src'),'/media/equipment-band.webp');
  await mobileEquipment.scrollIntoViewIfNeeded();
  await page.waitForFunction(()=>document.querySelector('.equipment-photo img')?.naturalWidth>0);
  assert.equal(await mobileEquipment.evaluate(card=>{
   const photo=card.querySelector('.equipment-photo').getBoundingClientRect();
   const buttons=[...card.querySelectorAll('.card-footer button')];
   return photo.right===card.getBoundingClientRect().right-1 && buttons.every(button=>{
    const bounds=button.getBoundingClientRect();
    return document.elementFromPoint(bounds.x+bounds.width/2,bounds.y+bounds.height/2)?.closest('button')===button;
   });
  }),true);
  await mobileEquipment.screenshot({path:'.tmp/equipment-card-mobile.png'});
  await messages.click();
  await page.locator('[data-unread=unread]').click();
  const unread=page.locator('.inbox-item.is-unread').first();
  await unread.waitFor();
  const messageId=await unread.getAttribute('data-message-id');
  const baseURL=`http://127.0.0.1:${port}`;
  const accountState=async()=>(await (await page.request.get(baseURL+'/api/state')).json()).data;
  const snapshot=await accountState();
  const important=snapshot.notifications.find(item=>String(item.id)===messageId);
  assert.equal(important.important,true,'An important unread notification appears first');
  assert.ok(snapshot.other_unread>0);
  const bulkRead=page.locator('.inbox-group-heading [data-action=read_other_notifications]');
  await bulkRead.click();
  await bulkRead.waitFor({state:'detached'});
  assert.equal(await page.locator('.notification-count').textContent(),String(snapshot.important_unread));
  const afterBulk=await accountState();
  assert.equal(afterBulk.other_unread,0);
  assert.equal(afterBulk.important_unread,snapshot.important_unread);
  const violationId=Number(JSON.parse(important.message_params).id);
  await unread.click();
  const opened=page.locator(`[data-message-id="${messageId}"]`);
  const expanded=page.locator(`#inbox-message-${messageId}`);
  await expanded.waitFor();
  assert.equal(await opened.getAttribute('aria-expanded'),'true');
  await opened.press('Enter');
  await expanded.waitFor({state:'hidden'});
  assert.equal(await opened.evaluate(node=>node.classList.contains('is-unread')),true);
  assert.equal(await opened.evaluate(node=>node===document.activeElement),true);
  await opened.press('Enter');
  await page.locator('[data-action=message_credit]').click();
  const record=page.locator(`#credit-record-${violationId}`);
  assert.equal(await record.evaluate(node=>node===document.activeElement),true);
  assert.ok(!(await accountState()).violations.find(item=>item.id===violationId).read_at);
  await page.locator('[data-message-section=inbox]').click();
  await opened.click();
  await page.locator('[data-action=read_notification]').click();
  await opened.waitFor({state:'detached'});
  assert.ok(!(await accountState()).violations.find(item=>item.id===violationId).read_at);
  await page.locator('[data-message-section=credit]').click();
  await page.locator('.credit-feed').waitFor();
  await record.locator('[data-action=violation_detail]').click();
  const appealDeadline=page.locator('#modal [datetime]').last();
  await appealDeadline.waitFor();
  const violation=(await accountState()).violations.find(item=>item.id===violationId);
  assert.equal(Date.parse(await appealDeadline.getAttribute('datetime'))-Date.parse(violation.read_at),7*86400000);
  await page.locator('[data-close]').click();
  await page.locator('#modal').waitFor({state:'hidden'});
  await page.goto(`http://127.0.0.1:${port}/#my-equipment`);
  await page.locator('#my-equipment').waitFor();
  assert.equal(await page.locator('[data-section-link=my-equipment]').getAttribute('aria-current'),'true');
  await page.setViewportSize({width:320,height:740});
  await page.locator('nav [data-page=activities]').click();
  assert.equal(await page.locator('.equipment-shortcut-card').evaluate(card=>card.children[0].offsetTop<card.children[1].offsetTop),true);
  await assertEqualNavWidths(page);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);

  const touch=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  touch.on('pageerror',error=>errors.push(error.message));
  await touch.goto(`http://127.0.0.1:${port}`);
  await touch.locator('[data-demo=user]').tap();
  await touch.locator('#auth-form button').tap();
  await touch.locator('.khan-shortcut').waitFor();
  await verifyKhanScroll(touch);
  const touchCard=touch.locator('.equipment-shortcut-card');
  await touchCard.evaluate(card=>card.scrollIntoView({block:'center',behavior:'instant'}));
  await touchCard.screenshot({path:'.tmp/khan-home-touch.png'});
  await touch.emulateMedia({reducedMotion:'reduce'});
  await touch.locator('.topbar-tools .language-toggle').tap();
  await touch.getByText('Browse equipment',{exact:true}).waitFor();
  await touch.getByText('Get started with Khan',{exact:true}).waitFor();
  await assertEqualNavWidths(touch);
  await touch.getByRole('button',{name:'Fitness equipment',exact:true}).tap();
  await touch.getByRole('heading',{name:'Fitness equipment',exact:true}).waitFor();
  const mobileGuide=touch.locator('.equipment-subnav [data-page=coach]');
  assert.equal(await mobileGuide.evaluate(button=>button.getBoundingClientRect().top>=document.querySelector('.topbar nav').getBoundingClientRect().bottom),true);
  await mobileGuide.tap();
  await touch.getByRole('heading',{name:'Khan Sports Guide'}).waitFor();
  assert.equal(await mobileGuide.getAttribute('aria-current'),'page');
  await touch.locator('.topbar-tools .language-toggle').tap();
  await touch.getByRole('heading',{name:'Khan 运动助手'}).waitFor();
  await touch.locator('.topbar').screenshot({path:'.tmp/khan-nav-mobile.png'});
  await touch.locator('nav [data-page=records]').tap();
  await touch.locator('.trip-map-viewport.is-visible').waitFor();
  await touch.getByRole('button',{name:/湖畔健走/}).tap();
  await touch.locator('.trip-map-caption strong').getByText('广州自行车轮滑极限运动中心',{exact:true}).waitFor();
  await touch.locator('.trip-overview').screenshot({path:'.tmp/trip-map-mobile.png'});
  assert.equal(await touch.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  await touch.close();

  execFileSync('python',['-c',`
import sqlite3, sys
with sqlite3.connect(sys.argv[1]) as db:
    db.execute("UPDATE users SET active=0 WHERE account='user@example.test'")
`,database]);
  await page.reload();
  await page.locator('#records-title').waitFor();
  assert.equal(await equipmentNav.count(),0);
  await messages.click();
  await page.locator('#messages-title').waitFor();
  assert.deepEqual(errors,[]);console.log('PASS: themes, keyboard and touch navigation, nested shortcuts, inactive accounts, activity details and reduced motion.');
 }finally{await browser?.close();server.kill();}
})().catch(error=>{console.error(error);process.exitCode=1;});
