'use strict';
// View owns presentation only. All permissions and business decisions are server-side.

// Inline vector artwork keeps the fitness identity crisp without external assets.
const muscleArt = `<svg viewBox="0 0 320 280" fill="none" aria-hidden="true"><path d="M55 222c-12-27-10-51 4-77l37-70c7-13 12-21 25-24l25-3 13 18-8 23-22 2-17 49c14-10 29-13 42-5 8-24 29-40 53-34 29 7 47 32 48 60l14 28c-22 41-65 64-112 59-44 8-76 0-102-26Z" fill="currentColor"/><path d="m97 76 16 13 18 2m-19 49-5 27m47-32c-17 7-25 22-22 40m40-34c21-8 41 2 47 18m-62 48c27 7 52 0 65-19" stroke="#191b20" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const dumbbellArt = `<svg viewBox="0 0 240 150" fill="none" aria-hidden="true"><g transform="rotate(-22 120 75)" stroke="currentColor" stroke-width="8" stroke-linejoin="round"><path d="M77 75h86"/><rect x="46" y="39" width="28" height="72" rx="7" fill="currentColor"/><rect x="27" y="52" width="19" height="46" rx="5"/><rect x="166" y="39" width="28" height="72" rx="7" fill="currentColor"/><rect x="194" y="52" width="19" height="46" rx="5"/></g></svg>`;
const brand = () => `<div class="brand"><span class="brand-mark">${muscleArt}</span><div>K's Muscle<small>GEAR UP. GET STRONG.</small></div></div>`;
function gearArt(type) {
  if (/哑铃|杠铃|力量|dumbbell|weight/i.test(type)) return dumbbellArt;
  if (/背包/.test(type)) return `<svg viewBox="0 0 240 150" fill="none" stroke="currentColor" stroke-width="6" aria-hidden="true"><rect x="79" y="27" width="82" height="104" rx="23"/><path d="M103 27v-9h34v9M79 63h82M93 89h54v27H93zM68 55v58m104-58v58"/></svg>`;
  if (/照明/.test(type)) return `<svg viewBox="0 0 240 150" fill="none" stroke="currentColor" stroke-width="6" aria-hidden="true"><path d="M59 65h122v37H59z"/><circle cx="120" cy="84" r="29"/><circle cx="120" cy="84" r="16"/><path d="m97 28 7 12m39-12-7 12m-16-24v19"/></svg>`;
  return `<svg viewBox="0 0 240 150" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" aria-hidden="true"><path d="m93 27 48 99M139 25l-38 103M86 25l16-7m29 4 17 6M128 109l15-6m-49 6 16 5"/></svg>`;
}

const app = document.querySelector('#app');
const modal = document.querySelector('#modal');
const runFrameWidth=512,runFrameHeight=640;
let state, page = 'activities', filter = '全部', search = '', authMode = 'login', modalSubmit;
const labels = {user:'普通用户',leader:'活动领队',admin:'公司管理员',draft:'草稿',pending:'待审核',published:'已发布',running:'进行中',ended:'已结束',cancelled:'已取消',registered:'已报名',checked_in:'已签到',completed:'已完成',active:'在役',maintenance:'维修中',retired:'已停用',reserved:'待取用',borrowed:'借用中',overdue:'逾期未还',effective:'已生效',revoked:'已撤销',supported:'已支持',rejected:'已驳回',absence:'缺席',damage:'损坏',good:'完好',damaged:'损坏',interrupted:'活动中止',pending_inspection:'待验收',closed:'已关闭',approved:'已批准'};
const text = value => String(value ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const label = value => labels[value] || value;
const userText = value => `<span data-user-content>${text(value)}</span>`;
const formatDate = value => new Intl.DateTimeFormat(I18n.language,{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(value));
const date = value => value ? `<time datetime="${text(value)}" data-date>${formatDate(value)}</time>` : '—';
const local = value => {const d = new Date(new Date(value).getTime()+8*3600000);return d.toISOString().slice(0,16);};
const zoned = value => value ? value + ':00+08:00' : '';
const button = (action,id,caption,cls='') => `<button type="button" class="${cls}" data-action="${action}" data-id="${id}">${caption}</button>`;
const badge = value => `<span class="badge ${['pending','overdue','maintenance'].includes(value)?'warn':''}">${text(label(value))}</span>`;
const empty = message => `<div class="empty">${message}</div>`;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const sections = {
  sessions:'activities', 'my-registrations':'records', 'my-equipment':'records'
};
const sportOptions = [['hiking','轻徒步'],['walking','健走'],['strength','基础力量'],['core','核心训练']];
let transitionVersion = 0;
async function transitionContent(update) {
  const version = ++transitionVersion;
  const current = document.querySelector('#content');
  const pages = ['activities','equipment','coach','records','messages','leader','admin','audit'];
  const direction = pages.indexOf(pendingPage) >= pages.indexOf(page) ? 1 : -1;
  if (current && !reducedMotion.matches) {
    await current.animate([{opacity:1,transform:'translateX(0) scale(1)'},{opacity:0,transform:`translateX(${-direction*12}px) scale(.992)`}],
      {duration:140,easing:'cubic-bezier(.4,0,1,1)',fill:'forwards'}).finished.catch(()=>{});
  }
  if (version !== transitionVersion) return;
  update();
  const next = document.querySelector('#content');
  if (next && page !== 'activities' && !reducedMotion.matches) {
    next.animate([{opacity:0,transform:`translateX(${direction*28}px) scale(.995)`},{opacity:1,transform:'translateX(0) scale(1)'}],
      {duration:460,easing:'cubic-bezier(.16,1,.3,1)'});
  }
}
let pendingPage = 'activities';
let latestOperation = '';

async function api(path,data) {
  const response = await fetch('/api/'+path,{method:data?'POST':'GET',headers:data?{'Content-Type':'application/json','X-Requested-With':'TrailTogether'}:{},body:data?JSON.stringify(data):undefined});
  const result = await response.json();
  if(!response.ok) { const error = new Error(`${result.error.message}\n请求编号：${result.request_id}`); error.status=response.status; error.code=result.error.code; throw error; }
  return result.data;
}
function toast(message) { const el=document.querySelector('#toast');el.textContent=message;el.classList.add('visible');setTimeout(()=>el.classList.remove('visible'),4500); }
async function refresh() {
  try { showSession(await api('state')); }
  catch(error) {if(error.status===401){state=null;renderAuth();}else toast(error.message);}
}
function showSession(snapshot) {
  const firstRender = !state;
  const previousLoanRoot = document.querySelector('#my-equipment');
  const loanScroll = previousLoanRoot ? scrollY : null;
  state=snapshot;
  const section = location.hash.slice(1);
  if (firstRender && Object.hasOwn(sections,section)) {
    page = sections[section];
    if (page==='records') recordsSection = section;
  }
  render();
  if (loanScroll!==null && equipmentLoans) equipmentLoans.restoreScroll = loanScroll;
  if (firstRender && Object.hasOwn(sections,section)) revealSection(section,'instant');
}
function field(name,title,type='text',value='',required=true) {return `<label>${title}<input name="${name}" type="${type}" value="${text(value)}" ${required?'required':''}></label>`;}
function area(name,title,value='') {return `<label>${title}<textarea name="${name}" required>${text(value)}</textarea></label>`;}
const imageField = '<label>证据图片（可选，最多 3 张 JPEG 或 PNG）<input name="images" type="file" accept="image/jpeg,image/png" multiple></label>';
async function formData(form) {
  const entries = new FormData(form);
  const images = entries.getAll('images').filter(file=>file.size);
  entries.delete('images');
  if(images.length>3 || images.some(file=>file.size>5*1024*1024)) throw new Error('最多上传3张图片，每张不超过5 MiB');
  const data = Object.fromEntries(entries);
  if(images.length) data.images = await Promise.all(images.map(file=>new Promise((resolve,reject)=>{
    const reader = new FileReader();
    reader.onload = ()=>resolve(String(reader.result).split(',')[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  })));
  return data;
}
function select(name,title,options,value='') {return `<label>${title}<select name="${name}">${options.map(([v,l])=>`<option value="${text(v)}" ${String(v)===String(value)?'selected':''}>${text(l)}</option>`).join('')}</select></label>`;}
function dialog(title,body,onSubmit,submitLabel='确认提交') {
  modal.classList.remove('booking-dialog');
  document.querySelector('#modal-title').textContent=title;
  document.querySelector('#modal-body').innerHTML=body;
  document.querySelector('#modal-error').textContent='';
  const submit=document.querySelector('#modal-form [type=submit]');submit.textContent=submitLabel;submit.hidden=!onSubmit;
  submit.disabled=false;
  modalSubmit=onSubmit;modal.showModal();setupCoachPickers(modal);setupRecordLists(modal);
}
async function dismissModal() {
  if (!modal.open || modal.dataset.closing) return;
  modal.dataset.closing = 'true';
  if (!reducedMotion.matches) {
    await modal.animate([{opacity:1,transform:'translateY(0) scale(1)'},{opacity:0,transform:'translateY(16px) scale(.98)'}],
      {duration:160,easing:'cubic-bezier(.4,0,1,1)'}).finished.catch(()=>{});
  }
  modal.close();
  delete modal.dataset.closing;
}
document.querySelector('[data-close]').onclick=dismissModal;
modal.addEventListener('cancel',event=>{event.preventDefault();dismissModal();});
modal.addEventListener('click',event=>{
  if (event.target !== modal) return;
  const rect=modal.getBoundingClientRect();
  if (event.clientX<rect.left || event.clientX>rect.right || event.clientY<rect.top || event.clientY>rect.bottom) dismissModal();
});
document.querySelector('#modal-form').onsubmit=async event=>{
  event.preventDefault(); if(!modalSubmit)return;
  const submit=event.target.querySelector('[type=submit]');submit.disabled=true;
  try {
    const result=await modalSubmit(await formData(event.target));
    modal.close();
    if(result?.afterClose){await result.afterClose();return;}
    await refresh();
    if(result?.afterRefresh) result.afterRefresh();
    else document.querySelector('.operations-detail-open #operations-detail-title, .operations-item[aria-current=true], #operations-queue-title')?.focus({preventScroll:true});
    toast('操作成功');
  }
  catch(error){document.querySelector('#modal-error').textContent=error.message;}
  finally{submit.disabled=false;}
};
const command=async (action,data)=>{
  const operation_id = data.operation_id || globalThis.crypto.randomUUID();
  latestOperation = operation_id;
  const payload = {...data,operation_id};
  try {
    return await api('commands/'+action,payload);
  } catch(error) {
    if(error.status) throw error;
    const path = 'operation?id='+encodeURIComponent(operation_id);
    try {
      const result = await api(path);
      if(result.error) throw Object.assign(new Error(result.error[1]),{status:result.error[2]});
      return result;
    } catch(queryError) {
      if(queryError.status===404) {
        try { return await api('commands/'+action,payload); }
        catch(retryError) { if(retryError.status) throw retryError; }
      } else if(queryError.status) throw queryError;
      throw new Error('暂时无法确认操作结果。查询编号：'+operation_id);
    }
  }
};

// Keep the entry on the same document so the next view can be rendered behind it.
async function playLoginEntrance(button, sprite, enter){
  const {gsap}=window;
  if(!sprite || !gsap || reducedMotion.matches || document.hidden){
    enter();
    return;
  }
  const bounds=button.getBoundingClientRect();
  const x=Math.max(0,Math.min(innerWidth,bounds.left+bounds.width/2));
  const y=Math.max(0,Math.min(innerHeight,bounds.top+bounds.height/2));
  const radius=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y))+2;
  const overlay=document.createElement('div');
  overlay.className='login-entrance';
  overlay.dataset.stage='cover';
  overlay.setAttribute('aria-hidden','true');
  overlay.innerHTML=`<div class="login-entrance-cover"><div class="login-entrance-rush"></div></div><canvas class="login-entrance-runner" width="${runFrameWidth}" height="${runFrameHeight}" hidden></canvas>`;
  const cover=overlay.querySelector('.login-entrance-cover');
  const rush=overlay.querySelector('.login-entrance-rush');
  const runner=overlay.querySelector('canvas');
  const circle=size=>`circle(${size}px at ${x}px ${y}px)`;
  const boundary=progress=>`polygon(${progress-9}% 0, 100% 0, 100% 100%, ${progress}% 100%)`;
  cover.style.clipPath=circle(0);
  document.body.append(overlay);
  app.inert=true;
  const events=new AbortController();
  let timeline;
  let completePhase;
  let cancelled=false;
  const skip=()=>{
    cancelled=true;
    timeline?.kill();
    completePhase?.();
  };
  const options={signal:events.signal};
  document.addEventListener('keydown',event=>{if(event.key==='Escape')skip();},options);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)skip();},options);
  reducedMotion.addEventListener('change',()=>{if(reducedMotion.matches)skip();},options);
  const play=build=>new Promise(resolve=>{
    completePhase=resolve;
    timeline=gsap.timeline({onComplete:resolve,onInterrupt:resolve});
    build(timeline);
  });
  let paint;
  let near;
  try{
    await play(tl=>tl.to(cover,{clipPath:circle(radius),duration:.43,ease:'power3.inOut'}));
    if(!cancelled){
      cover.style.clipPath='none';
      const ctx=runner.getContext('2d');
      if(sprite.complete && sprite.naturalWidth===runFrameWidth*4 && sprite.naturalHeight===runFrameHeight*4 && ctx){
        overlay.dataset.stage='run';
        runner.hidden=false;
        gsap.set(runner,{xPercent:-46,yPercent:-44,scale:.15,y:32,transformOrigin:'46% 44%'});
        const size=runner.offsetWidth;
        near=Math.max(innerWidth/(size*.42),innerHeight/(size*.55))*1.06;
        const stride={frame:0};
        let last=-1;
        paint=()=>{
          const frame=Math.floor(stride.frame)%16;
          if(frame===last)return;
          last=frame;
          ctx.clearRect(0,0,runFrameWidth,runFrameHeight);
          ctx.drawImage(sprite,(frame%4)*runFrameWidth,Math.floor(frame/4)*runFrameHeight,runFrameWidth,runFrameHeight,0,0,runFrameWidth,runFrameHeight);
        };
        paint();
        await play(tl=>tl
          .to(runner,{scale:near,y:0,duration:.96,ease:'power3.in'},0)
          .to(stride,{frame:32,duration:.96,ease:'none',onUpdate:paint},0)
          .to(rush,{opacity:.33,scale:1.22,duration:.65,ease:'power2.in'},.31));
      }
    }
  }catch{
    skip();
  }
  try{
    enter();
    if(!cancelled){
      overlay.dataset.stage='reveal';
      const wipe={progress:0};
      await play(tl=>{
        tl.to(wipe,{progress:110,duration:.37,ease:'power2.inOut',onUpdate:()=>{
          cover.style.clipPath=boundary(wipe.progress);
        }},0);
        if(paint)tl.to(runner,{x:innerWidth*1.45,scale:near*1.12,duration:.37,ease:'power2.inOut'},0);
      });
    }
  }finally{
    events.abort();
    overlay.remove();
    app.inert=false;
  }
}

function renderAuth() {

  window.KhanAvatar?.mount(null);
  disposeTripMap();
  resetHomeMotion();
  resetGuideMotion();
  topbarObserver.disconnect();
  closeEquipmentMenu?.();
  app.innerHTML=`<div class="auth"><section class="auth-story">${brand()}<h1>借到好器材，<br>练出你的<br>下一步。</h1><p>共享健身器材 · 预约运动活动 · 一起变强</p><p class="small">户外健身活动与共享装备协同调度平台</p></section><section class="auth-content"><div class="eyebrow">YOUR NEXT REP STARTS HERE</div><h2>${authMode==='signup'?'加入 K’s Muscle':authMode==='reset'?'找回密码':'欢迎回来'}</h2><p class="muted">${authMode==='reset'?'使用已验证的邮箱或手机号重置密码。':'登录后即可报名活动、预约装备，管理你的户外计划。'}</p><div class="auth-tabs"><button type="button" data-auth="login" aria-pressed="${authMode==='login'}">登录</button><button type="button" data-auth="signup" aria-pressed="${authMode==='signup'}">注册</button></div><form id="auth-form">${authMode==='signup'?field('name','你的姓名'):''}${field('account','邮箱 / 手机号')}${authMode!=='reset'?field('password','密码（10–128位）','password'):''}<p id="auth-error" class="form-error" role="alert"></p><button class="primary">${authMode==='signup'?'验证并注册':authMode==='reset'?'获取验证码':'登录并探索'}</button></form><button class="subtle" data-auth="reset">忘记密码</button><div class="demo">本机教学账号（须以 --demo 启动）<br>统一密码：TrailDemo2026!<br><button data-demo="user">普通用户</button><button data-demo="leader">活动领队</button><button data-demo="admin">管理员</button></div></section></div>`;
  document.querySelector('#auth-form').onsubmit=async event=>{
    event.preventDefault();
    const form=event.currentTarget;
    const b=form.querySelector('button');
    if(b.disabled)return;
    b.disabled=true;b.setAttribute('aria-busy','true');
    const errorMessage=form.querySelector('#auth-error');
    errorMessage.textContent='';
    try {
      const data=Object.fromEntries(new FormData(form));
      if(authMode==='signup' || authMode==='reset'){
        const mode=authMode;
        const challenge=await api(mode==='signup'?'verify-contact':'reset-request',{account:data.account});
        showVerification(mode,data,challenge);
      } else {
        let sprite;
        if(!reducedMotion.matches && window.gsap){
          sprite=new Image();
          sprite.src='/media/khan-run-sheet.webp';
        }
        await api('login',data);
        const snapshot=await api('state');
        await playLoginEntrance(b,sprite,()=>{
          window.scrollTo({top:0,behavior:'instant'});
          showSession(snapshot);
        });
        const section=document.getElementById(location.hash.slice(1));
        (section?.querySelector('h2[tabindex]')||section||document.querySelector('#app-main'))?.focus({preventScroll:true});
      }
    } catch(error){errorMessage.textContent=error.message;}
    finally{b.disabled=false;b.removeAttribute('aria-busy');}

  };
}
function showVerification(mode, original, result) {
  const note = result.demo_code ? `<p class="notice">教学验证码：${text(result.demo_code)}</p>` : '';
  const password = mode==='reset' ? field('password','新密码（10–128位）','password') : '';
  dialog('验证联系方式',note+field('code','6 位验证码')+password,async data=>{
    await api(mode,{...original,...data,challenge:result.challenge});
    authMode='login';
    return {afterRefresh:()=>renderAuth()};
  });
}
let closeEquipmentMenu;
function setupEquipmentNav(topbar) {
  const group = topbar.querySelector('.equipment-nav');
  if (!group) return;
  const trigger = group.querySelector('[data-page=equipment]');
  const menu = group.querySelector('#equipment-nav-menu');
  const item = menu.querySelector('[data-page=coach]');
  const subnav = topbar.querySelector('.equipment-subnav');
  let closeTimer;
  let openListeners;

  function position() {
    const anchor = trigger.getBoundingClientRect();
    const maxLeft = document.documentElement.clientWidth - menu.offsetWidth - 12;
    menu.style.left = `${Math.max(12,Math.min(anchor.left,maxLeft))}px`;
    menu.style.top = `${anchor.bottom + 4}px`;
  }
  function close() {
    clearTimeout(closeTimer);
    openListeners?.abort();
    openListeners = undefined;
    menu.hidePopover();
    trigger.setAttribute('aria-expanded','false');
  }
  function open() {
    clearTimeout(closeTimer);
    if (openListeners || subnav?.getClientRects().length) return;
    menu.showPopover();
    trigger.setAttribute('aria-expanded','true');
    position();
    openListeners = new AbortController();
    const {signal} = openListeners;
    window.addEventListener('resize',position,{signal});
    window.addEventListener('scroll',position,{signal,capture:true,passive:true});
    document.addEventListener('pointerdown',event=>{
      if (!group.contains(event.target)) close();
    },{signal});
    document.addEventListener('keydown',event=>{
      if (event.key !== 'Escape') return;
      if (menu.contains(document.activeElement)) trigger.focus({preventScroll:true});
      close();
    },{signal});
  }

  trigger.addEventListener('focus',()=>{
    if (trigger.matches(':focus-visible')) open();
  });
  trigger.addEventListener('keydown',event=>{
    if (event.key !== 'ArrowDown') return;
    open();
    if (!openListeners) return;
    event.preventDefault();
    item.focus();
  });
  group.addEventListener('pointerenter',event=>{
    if (event.pointerType === 'mouse') open();
  });
  group.addEventListener('pointerleave',event=>{
    if (event.pointerType !== 'mouse' || !openListeners) return;
    closeTimer = setTimeout(()=>{
      if (!menu.contains(document.activeElement) && !trigger.matches(':focus-visible')) close();
    },180);
  });
  group.addEventListener('focusout',event=>{
    if (!group.contains(event.relatedTarget)) close();
  });
  trigger.addEventListener('click',close);
  menu.addEventListener('click',()=>{
    if (page === 'coach' && !guideOrigin) trigger.focus({preventScroll:true});
    close();
  });
  return close;
}

function render() {
  disposeTripMap();
  auditChart?.destroy();
  auditChart=null;
  const pages=[['activities','发现活动','活动'],['equipment','健身器材','器材'],['coach','Khan 运动助手','Khan'],['records','我的行程','行程'],['messages','消息与信用','消息']];
  if(state.user.active && state.user.role==='leader')pages.push(['leader','领队工作台','领队']);
  if(state.user.active && state.user.role==='admin')pages.push(['admin','管理控制台','管理'],['audit','审计与统计','审计']);
  if(!state.user.active) pages.splice(0,3);
  if(!pages.some(item=>item[0]===page))page=state.user.active?'activities':'records';
  resetHomeMotion();
  resetGuideMotion();
  topbarObserver.disconnect();
  closeEquipmentMenu?.();
  const navItems = pages.filter(([id])=>!['coach','messages'].includes(id)).map(([id,name,shortName])=>{
    const active = page===id || (id==='equipment' && page==='coach');
    const attrs = `data-page="${id}" class="${active?'active':''}" aria-label="${name}" ${page===id?'aria-current="page"':''}`;
    const caption = `<span class="nav-full">${name}</span><span class="nav-short" aria-hidden="true">${shortName}</span>`;
    if (id==='activities') return `<a ${attrs} href="/#sessions" data-section-link="sessions">${caption}</a>`;
    if (id==='equipment') return `<div class="equipment-nav">
      <button type="button" ${attrs} aria-expanded="false" aria-controls="equipment-nav-menu">${caption}</button>
      <div id="equipment-nav-menu" popover="manual">
        <button type="button" data-page="coach" ${page==='coach'?'aria-current="page"':''}>Khan 运动助手</button>
      </div>
    </div>`;
    return `<button type="button" ${attrs}>${caption}</button>`;
  }).join('');
  const crumb = page==='coach' ? '<span>器材</span> / Khan' : pages.find(([id])=>id===page)?.[2]||'';
  app.innerHTML=`<div class="shell ${page==='activities'?'is-home':''}"><a class="skip-link" href="#app-main" data-section-link="app-main">跳到主要内容</a>
    <aside class="topbar">
      <a class="home-brand" href="/" aria-label="K's Muscle 首页">${brand()}</a>
      <nav aria-label="主导航"><div class="main-nav-items">${navItems}</div></nav>
      <div class="topbar-tools">
        <button type="button" class="message-shortcut" data-page="messages" aria-label="消息与信用"${page==='messages'?' aria-current="page"':''}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/></svg>
          <span class="notification-count">${notificationBadgeCount()}</span>
        </button>
        <div class="profile"><span class="avatar">${text(state.user.name[0])}</span><span class="profile-name">${userText(state.user.name)}</span><button data-action="logout" title="退出" aria-label="退出">↗</button></div>
      </div>
      ${page==='equipment' || page==='coach' ? `<div class="equipment-subnav" role="group" aria-label="健身器材子菜单"><button type="button" data-page="coach" ${page==='coach'?'aria-current="page"':''}>Khan 运动助手</button></div>` : ''}
    </aside>
    <main class="main" id="app-main" tabindex="-1"><header class="workspace-header"><span class="crumb">K's Muscle &nbsp; / &nbsp; <span>${crumb}</span></span></header><div id="content"></div><footer class="footer"><div>${brand()}<p>K's Muscle · 让每一份力量被共享</p></div><div><span>线下交接 · 线上协同</span><small>时间统一显示为北京时间 UTC+8</small></div><button data-scroll="top" aria-label="回到顶部">↑</button></footer></main><div class="scroll-progress" aria-hidden="true"></div></div>`;
  const topbar = app.querySelector('.topbar');
  closeEquipmentMenu = setupEquipmentNav(topbar);
  setTopbarHeight(topbar);
  topbarObserver.observe(topbar);
  const renderers={activities:activitiesView,equipment:equipmentView,coach:coachView,records:recordsView,messages:messagesView,leader:leaderView,admin:adminView,audit:auditView};
  document.querySelector('.main').classList.toggle('guide-main',page==='coach');
  document.querySelector('.main').classList.toggle('messages-main',page==='messages');
  document.querySelector('#content').innerHTML=(renderers[page]||activitiesView)();
  const avatar = app.querySelector('.khan-avatar');
  if (avatar) {
    const poster = avatar.querySelector('img');
    poster.decode().then(()=>avatar.classList.add('has-portrait')).catch(()=>{});
  }
  window.KhanAvatar?.mount(avatar);
  setupTripMap();
  mountEquipmentLoans();
  mountPagination();
  setupHomeMotion();
  updateScrollProgress();
  setupCoachPickers();
  setupRecordLists(document.querySelector('#content'));
  if(page==='audit') loadAuditReport();
  const searchInput=document.querySelector('#search');
  if(searchInput)searchInput.oninput=event=>{search=event.target.value;renderActivityResults();};
  if (page==='coach') {
    if (guideData) setupSportDeck();
    else loadGuide();
  }
}
function mountPagination(){
  if(page==='audit')return;
  for(const [collection,paging] of Object.entries(state.pagination||{})){
    if(!paging.has_more)continue;
    if (page==='coach' || (page==='activities' && collection!=='activities')
        || (page==='equipment' && collection!=='equipment')) continue;
    if (page==='records' && (recordsSection==='my-equipment' || collection!=='registrations')) continue;
    if (page==='messages' && !(messageSection==='inbox' ? collection==='notifications'
        : ['violations','appeals'].includes(collection))) continue;
    const more=document.createElement('button');more.type='button';more.dataset.collection=collection;
    more.append('加载更多',' · ',label(collection));
    more.onclick=async()=>{
      more.disabled=true;
      const snapshot = state;
      try{
        const result=await api('state?'+new URLSearchParams({[collection+'_offset']:paging.offset+paging.limit}));
        if (state!==snapshot || state.pagination[collection]!==paging) return;
        const records = new Map(state[collection].map(record=>[record.id,record]));
        for (const record of result[collection]) {
          if(collection==='notifications' && (records.get(record.id)?.read ||
            (!record.important && record.id<=(state.otherReadThrough||0)))) record.read=1;
          records.set(record.id,record);
        }
        state[collection]=[...records.values()];
        state.pagination[collection]=result.pagination[collection];
        if (more.isConnected) {
          const top = scrollY;
          if (page==='messages') redrawMessages();
          else {
            render();
            window.scrollTo({top,behavior:'instant'});
          }
          (document.querySelector(`[data-collection="${collection}"]`) ||
            document.querySelector('#sessions-title, #equipment-title, .records-timeline, #messages-title'))?.focus({preventScroll:true});
        }
      }catch(error){toast(error.message);more.disabled=false;}
    };
    const host = {activities:'#session-pagination',equipment:'#equipment-pagination',
      records:'#records-pagination',messages:'#messages-pagination'}[page] || '#content';
    document.querySelector(host).append(more);
  }
}
function heading(english,title,subtitle,extra=''){return `<div class="page-title"><div><div class="eyebrow">${english}</div><h1>${title}</h1><p class="muted">${subtitle}</p></div>${extra}</div>`;}
let guideSelection = {};
let guideOrigin = null;
let guideData;
let guideRequest = 0;
let guideStep = 0;
let guideBrowse = false;
let focusedSport = '';
const sportArtwork = {
  hiking: [650,432,'山径行进与下坡准备'],
  walking: [650,433,'从热身到稳定步频'],
  strength: [720,480,'热身、基础动作与器材'],
  core: [720,454,'呼吸控制与稳定动作']
};

function sportCover(sport){
  const art = Object.hasOwn(sportArtwork,sport.id) ? sportArtwork[sport.id] : null;
  return `<span class="sport-cover" data-flip-id="sport-${text(sport.id)}">
    ${art?`<img class="sport-photo" src="/media/guide-${sport.id}.webp" width="${art[0]}" height="${art[1]}" alt="" draggable="false">`:''}
    <span class="sport-caption"><strong>${userText(sport.name)}</strong>${art?`<span>${art[2]}</span>`:''}</span>
  </span>`;
}

const khanAvatar = `<span class="khan-avatar" aria-hidden="true" inert>
  <span class="khan-poster">
    <svg viewBox="0 0 96 128" width="96" height="128">
      <path d="M31 89h34l-3 22H51l-3-14-3 14H34z" fill="#353b48"/>
      <path d="M34 110h11v5H30zm17 0h11l4 5H51z" fill="#d8dbc5"/>
      <path d="M30 66q-9 5-10 21l-1 9 8 2 6-23m33-9q9 5 10 21l1 9-8 2-6-23" fill="#b87e51"/>
      <path d="M39 56h18c9 0 15 5 18 15l-12 5v15H33V76l-12-5c3-10 9-15 18-15z" fill="#345446"/>
      <path d="M42 58h12l2 31H40z" fill="#eee9d5"/>
      <circle cx="38" cy="72" r="2.4" fill="#c4e653"/>
      <rect x="29" y="22" width="38" height="36" rx="17" fill="#b87e51"/>
      <path d="M29 31c-5-21 24-24 32-16 7 1 10 9 6 16l-5-9c-10 8-15 5-26 5l-5 8z" fill="#26272a"/>
      <path d="M31 33h34m-32 0h12v7H33zm18 0h12v7H51z" fill="#243633" stroke="#243633" stroke-width="2.5" stroke-linejoin="round"/>
      <path d="M45 48q3 3 7 0" fill="none" stroke="#76492f" stroke-width="1.5" stroke-linecap="round"/>
    </svg>
    <img src="/media/khan-poster.webp" alt="" width="384" height="384" decoding="async">
  </span>
</span>`;

function coachView(){
  return `<section class="beginner-guide" aria-labelledby="guide-title">
    ${guideOrigin?button('return_from_guide',guideSelection.activity_id,'← 返回活动详情','subtle guide-back'):'<button type="button" class="subtle guide-back" data-page="equipment"><span aria-hidden="true">← </span><span>返回健身器材</span></button>'}
    <div class="guide-heading"><h1 id="guide-title" tabindex="-1">Khan 运动助手</h1>${khanAvatar}</div>
    <div id="guide-status" role="status"></div>
    <div id="guide-content">${guideData?guideContent(guideData):''}</div>
  </section>`;
}

function guideContent({sports,activity,guide}){
  const stages = ['准备','热身','正式进行','收尾'];
  const browsing = guideBrowse || !guide;
  const activityInfo = activity ? `<section class="guide-activity">
    <h2>${userText(activity.title)}</h2>
    <p>${date(activity.start)} — ${date(activity.end)} <span class="guide-place">${userText(activity.place)}</span></p>
    <details><summary>本场须知</summary>
      <dl class="detail-list">
        <dt>路线</dt><dd>${userText(activity.route)}</dd>
        <dt>领队安全提示</dt><dd>${userText(activity.safety)}</dd>
      </dl>
      <p class="small muted">本场活动的实际要求以领队说明为准。</p>
    </details>
  </section>` : '';
  const choices = sports.map(sport=>{
    const name = text(sport.name);
    return `<button type="button" class="${browsing?'sport-card':'sport-tab'}" data-guide-sport="${text(sport.id)}"
      aria-label="${name}" aria-pressed="${guide?.sport===sport.id}">${browsing? sportCover(sport):userText(sport.name)}
      ${browsing?'<span class="sport-arrow" aria-hidden="true">↗</span>':''}</button>`;
  }).join('');
  const selector = browsing ? `<div class="sport-selection">
      <div class="sport-selection-head"><h2 id="guide-sports-title">选择运动</h2>
        <div class="sport-navigation"><button type="button" data-guide-pan="-1" aria-label="上一项运动">←</button>
          <button type="button" data-guide-pan="1" aria-label="下一项运动">→</button></div>
      </div>
      <div class="sport-deck" role="group" aria-labelledby="guide-sports-title">${choices}</div>
    </div>` : `<div class="sport-switcher">
      <div class="guide-sports" role="group" aria-label="选择运动">${choices}</div>
      <button type="button" class="subtle sport-choose" data-guide-browse>查看全部运动 <span aria-hidden="true">↗</span></button>
    </div>`;
  return `${activityInfo}${selector}
    ${!browsing?`<section class="sport-guide" aria-label="${text(guide.name)}">
      <div class="sport-guide-cover">${sportCover({id:guide.sport,name:guide.name})}</div>
      <div class="guide-columns">
        <section class="guide-checklist"><h2>准备清单</h2>
          <ul>${guide.kit.map(item=>`<li>
            <div><span class="small muted"><span>${item.priority==='required'?'必备':'可选'}</span> · <span>${item.catalog_type?'可查看平台器材':'自备'}</span></span>
            <strong>${userText(item.name)}</strong></div>
            ${item.catalog_type?`<button type="button" data-catalog-type="${text(item.catalog_type)}">查看器材</button>`:''}
          </li>`).join('')}</ul>
        </section>
        <section class="guide-steps"><h2>运动流程</h2>
          <ol>${guide.steps.map((step,index)=>`<li class="${index<=guideStep?'is-reached':''}">
            <button type="button" data-guide-step="${index}" aria-expanded="${index===guideStep}" aria-controls="guide-step-${index}">
              <span class="step-node" aria-hidden="true"></span><span>${stages[index]}</span><span class="disclosure-mark" aria-hidden="true">+</span>
            </button>
            ${disclosure('guide-step-'+index,`<p>${userText(step)}</p>`,index===guideStep)}
          </li>`).join('')}</ol>
        </section>
      </div>
    </section>`:''}`;
}

let sportMotion;
let sportFlip;
let sportReveal;
let sportDeal;
let sportDeckEvents;
const narrowSportDeck = window.matchMedia('(max-width: 760px)');

function resetGuideMotion(){
  sportDeckEvents?.abort();
  sportDeckEvents = undefined;
  sportDeal?.progress(1);
  sportDeal = undefined;
  sportFlip?.progress(1);
  sportFlip = undefined;
  sportReveal?.cancel();
  sportReveal = undefined;
  sportMotion?.revert();
  sportMotion = undefined;
}

function dealSportCards(deck, cards){
  if (reducedMotion.matches || !window.gsap || cards.length<2) return;
  const {gsap} = window;
  const lastCard = cards.at(-1);
  const edge = narrowSportDeck.matches
    ? deck.clientWidth-lastCard.offsetWidth-12
    : lastCard.offsetLeft;
  const positions = cards.map(card=>edge-card.offsetLeft);
  const deal = gsap.timeline({
    onComplete(){
      gsap.set(cards,{clearProps:'transform,zIndex'});
      sportDeal = undefined;
    }
  });
  sportDeal = deal;
  gsap.set(cards,{
    x:index=>positions[index]-index*6,
    y:index=>index*4,
    rotation:index=>2-index*2.2,
    zIndex:index=>cards.length-index
  });
  deal.to(cards,{x:0,y:0,rotation:0,duration:.68,stagger:.115,ease:'power3.inOut'},.16);
}

function setupSportDeck(deal=false){
  const deck = document.querySelector('.sport-deck');
  if (!deck) return;
  const cards = [...deck.querySelectorAll('.sport-card')];
  const previous = deck.parentElement.querySelector('[data-guide-pan="-1"]');
  const next = deck.parentElement.querySelector('[data-guide-pan="1"]');
  sportDeckEvents = new AbortController();
  const {signal} = sportDeckEvents;
  const sync = ()=>{
    previous.disabled = deck.scrollLeft < 4;
    next.disabled = deck.scrollLeft >= deck.scrollWidth-deck.clientWidth-4;
  };
  deck.addEventListener('scroll',sync,{passive:true,signal});
  window.addEventListener('resize',sync,{passive:true,signal});
  window.addEventListener('resize',()=>sportDeal?.progress(1),{passive:true,signal});
  deck.addEventListener('focusin',event=>{
    if(event.target.matches(':focus-visible')) sportDeal?.progress(1);
  },{signal});
  deck.addEventListener('pointerdown',event=>{
    if(event.pointerType!=='mouse') sportDeal?.progress(1);
  },{passive:true,signal});
  const restoreScroll = ()=>{
    if (!narrowSportDeck.matches) return;
    const focused = cards.find(card=>card.dataset.guideSport===focusedSport);
    if (focused) deck.scrollTo({left:focused.offsetLeft-parseFloat(getComputedStyle(deck).paddingLeft),behavior:'instant'});
  };
  narrowSportDeck.addEventListener('change',restoreScroll,{signal});
  restoreScroll();
  sync();
  const {gsap} = window;
  if (!gsap) return;
  if (deal) dealSportCards(deck,cards);
  sportMotion = gsap.matchMedia();
  sportMotion.add('(min-width: 761px) and (hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)',()=>{
    const listeners = new AbortController();
    const {signal} = listeners;
    const moves = cards.map(card=>({
      card,
      x:gsap.quickTo(card,'x',{duration:.4,ease:'power3.out'}),
      y:gsap.quickTo(card,'y',{duration:.4,ease:'power3.out'}),
      turn:gsap.quickTo(card,'rotation',{duration:.4,ease:'power3.out'}),
    }));
    deck.addEventListener('pointermove',event=>{
      if (event.pointerType!=='mouse' || sportDeal) return;
      const rect = deck.getBoundingClientRect();
      const index = gsap.utils.clamp(0,cards.length-1,(event.clientX-rect.left)*cards.length/rect.width-.5);
      moves.forEach(({card,x,y,turn},position)=>{
        const distance = position-index;
        const lift = Math.max(0,1-Math.abs(distance));
        const stack = Math.round(lift*10);
        if (card.style.zIndex!==String(stack)) card.style.zIndex = stack;
        x(gsap.utils.clamp(-1,1,distance)*13);
        y(-lift*20);
        turn(gsap.utils.clamp(-1,1,distance)*5);
      });
    },{signal,passive:true});
    const flatten = ()=>moves.forEach(({card,x,y,turn})=>{
      if (sportDeal) return;
      card.style.zIndex = '';
      x(0);y(0);turn(0);
    });
    deck.addEventListener('pointerleave',flatten,{signal});
    deck.addEventListener('pointercancel',flatten,{signal});
    return ()=>{
      listeners.abort();
      cards.forEach(card=>{card.style.zIndex='';});
    };
  });
}

function panSportDeck(direction){
  sportDeal?.progress(1);
  const deck = document.querySelector('.sport-deck');
  const cards = [...deck.querySelectorAll('.sport-card')];
  const padding = parseFloat(getComputedStyle(deck).paddingLeft);
  const maximum = deck.scrollWidth-deck.clientWidth;
  const stops = cards.map(card=>Math.min(card.offsetLeft-padding,maximum));
  const stop = direction>0 ? stops.find(left=>left>deck.scrollLeft+4)
    : stops.findLast(left=>left<deck.scrollLeft-4);
  if (stop!==undefined) deck.scrollTo({left:stop,behavior:reducedMotion.matches?'instant':'smooth'});
}

function drawGuide(content, data, sport, reveal, deal=false){
  const noticesOpen = content.querySelector('.guide-activity details')?.open;
  const source = sport && content.querySelector(`[data-flip-id="sport-${CSS.escape(sport)}"]`);
  const {gsap,Flip} = window;
  let snapshot;
  if (source && !reducedMotion.matches && gsap && Flip) {
    gsap.registerPlugin(Flip);
    snapshot = Flip.getState(source);
  }
  resetGuideMotion();
  content.innerHTML = guideContent(data);
  if (noticesOpen && data.activity) content.querySelector('.guide-activity details').open = true;
  setupSportDeck(deal);
  if (snapshot) {
    const target = content.querySelector(`[data-flip-id="sport-${CSS.escape(sport)}"]`);
    if (target) sportFlip = Flip.from(snapshot,{targets:target,duration:.64,ease:'power3.inOut',scale:true,
      zIndex:10,clearProps:true});
  }
  const body = reveal && content.querySelector('.guide-columns');
  if (body && !reducedMotion.matches) {
    sportReveal = body.animate([{opacity:0,transform:'translateX(18px)'},{opacity:1,transform:'translateX(0)'}],
      {duration:360,delay:snapshot?160:0,easing:'cubic-bezier(.2,.65,.35,1)',fill:'backwards'});
  }
}

async function loadGuide(sport, restoreFocus=false){
  if (sport) guideSelection.sport = sport;
  const request = ++guideRequest;
  const status = document.querySelector('#guide-status');
  const content = document.querySelector('#guide-content');
  const pending = document.createElement('span');
  pending.className = guideData ? 'visually-hidden' : '';
  pending.textContent = I18n.t('正在加载指南…');
  status.replaceChildren(pending);
  content.setAttribute('aria-busy','true');
  try {
    const data = await api('guide?'+new URLSearchParams({...guideSelection,lang:I18n.language}));
    if (request !== guideRequest || !content.isConnected) return;
    const activeStep = document.activeElement?.dataset.guideStep;
    const activeSport = document.activeElement?.dataset.guideSport;
    const focusSelection = document.activeElement?.matches('[data-guide-sport],[data-action=retry_guide]');
    const changedSport = guideData?.guide?.sport!==data.guide?.sport;
    if (changedSport) guideStep = 0;
    const animateSport = Boolean(sport) && (guideBrowse || changedSport);
    if (sport) {
      guideBrowse = false;
      focusedSport = sport;
    }
    status.textContent = '';
    drawGuide(content,data,animateSport && data.guide?.sport,animateSport,!guideData && !data.guide);
    if (animateSport && data.guide) window.KhanAvatar?.greet();
    guideData = data;
    if (activeStep!==undefined) {
      content.querySelector(`[data-guide-step="${activeStep}"]`)?.focus({preventScroll:true});
    } else if (restoreFocus && focusSelection) {
      (content.querySelector('[aria-pressed=true]') || content.querySelector('[data-guide-sport]'))?.focus({preventScroll:true});
    } else if (activeSport) {
      content.querySelector(`[data-guide-sport="${CSS.escape(activeSport)}"]`)?.focus({preventScroll:true});
    }
  } catch(error) {
    if (request !== guideRequest || !content.isConnected) return;
    const message = document.createElement('span');
    message.textContent = error.message;
    status.replaceChildren(message);
    status.insertAdjacentHTML('beforeend',button('retry_guide','','重新加载指南'));
  } finally {
    if (request === guideRequest) content.removeAttribute('aria-busy');
  }
}

function openActivityGuide(id){
  guideOrigin = {page, scroll:scrollY};
  guideSelection = {activity_id:id};
  guideData = undefined;
  guideStep = 0;
  guideBrowse = false;
  focusedSport = '';
  modal.close();
  page = pendingPage = 'coach';
  render();
  window.scrollTo({top:0,behavior:'instant'});
  document.querySelector('#guide-title').focus({preventScroll:true});
}
function activityPhoto(activity){
  const place = activity.place || '';
  if (/白云山|baiyun mountain/i.test(place)) return ['/media/activity-baiyun.webp','白云山',780,585];
  if (/中心湖地铁站 B 出口|大学城中心湖|^Central Lake Metro Station, Exit B$/i.test(place)) {
    return ['/media/activity-central-lake.webp','大学城中心湖',780,585];
  }
  if (/火炉山|huolu mountain/i.test(place)) return ['/media/activity-huolu.webp','火炉山',780,585];
  if (['strength','core','hiking','walking'].includes(activity.sport_type)) {
    const [width,height] = sportArtwork[activity.sport_type];
    return [`/media/guide-${activity.sport_type}.webp`,'场景参考图',width,height];
  }
  if (/校园运动中心|campus sports centre/i.test(place)) {
    return ['/media/guide-strength.webp','场景参考图',...sportArtwork.strength.slice(0,2)];
  }
  return null;
}

function listingPhoto(photo,kind){
  if(!photo)return '';
  const [src,caption,width,height]=photo;
  return `<figure class="${kind}-photo">
    <img src="${src}" alt="" width="${width}" height="${height}" loading="lazy" decoding="async">
    <figcaption>${caption}</figcaption>
  </figure>`;
}

function activityCard(activity){
  const status = activity.status==='published' ? '正在招募' : label(activity.status);
  return `<article class="card activity-card">
    ${listingPhoto(activityPhoto(activity),'activity')}
    <div class="activity-card-content">
      <h3>${userText(activity.title)}</h3>
      <div class="activity-when-where">
        <div class="activity-time">${date(activity.start)} — ${date(activity.end)}</div>
        <div class="activity-place">${userText(activity.place)}</div>
      </div>
      <div class="activity-meta">
        <span class="activity-state ${activity.status==='published'?'is-open':''}">${status}</span>
        <span>${text(activity.difficulty)}</span>
        <span>${activity.enrolled} / ${activity.capacity} 人已报名</span>
      </div>
      ${button('activity',activity.id,'查看活动 →','activity-link')}
    </div>
  </article>`;
}
function activityResults(){
  const query = search.trim().toLocaleLowerCase(I18n.language);
  const matches = state.activities.filter(activity=>
    ['published','running','ended'].includes(activity.status) &&
    (filter==='全部'||activity.difficulty===filter) &&
    [activity.title,I18n.content(activity.title,'en')].some(title=>title.toLocaleLowerCase(I18n.language).includes(query))
  );
  return matches.length
    ? `<div class="grid activity-grid">${matches.map(activityCard).join('')}</div>`
    : empty('暂时没有符合条件的活动，换个条件试试。');
}
function renderActivityResults(){
  document.querySelector('#activity-results').innerHTML=activityResults();
  document.querySelectorAll('[data-filter]').forEach(control=>{
    const selected = filter===control.dataset.filter;
    control.classList.toggle('selected',selected);
    control.setAttribute('aria-pressed',String(selected));
  });
  if (homeMotion) window.ScrollTrigger?.refresh(true);
}
const equipmentPhotos = [
  [/登山杖|徒步杖|(?:trekking|hiking) poles?/i,'poles-light'],
  [/背包|backpack|rucksack/i,'backpack'],
  [/头灯|headlamp/i,'headlamp'],
  [/哑铃|dumbbell/i,'dumbbell'],
  [/训练垫|瑜伽垫|(?:exercise|training|yoga) mat/i,'mat'],
  [/弹力带|阻力带|resistance bands?/i,'band']
];

function equipmentPhoto(item){
  const photoType = equipmentPhotos.find(([pattern])=>pattern.test(item.type) || pattern.test(item.name))?.[1];
  const photo = photoType==='poles-light' && /碳纤维|carbon/i.test(item.name) ? 'poles-carbon' : photoType;
  return photo?[`/media/equipment-${photo}.webp`,'器材参考图',700,475]:null;
}

function equipmentCard(item,caption){
  const photo = equipmentPhoto(item);
  return `<article class="card equipment-card${photo?' has-equipment-photo':''}">
    ${listingPhoto(photo,'equipment') || `<div class="equipment-thumb" aria-hidden="true">${gearArt(item.type)}</div>`}
    <div class="equipment-card-body">
      <h3>${userText(item.name)}</h3>
      <div class="listing-tags">${userText(item.asset)} · <span>${label(item.status)}</span></div>
      <div class="listing-details">${userText(item.place)}</div>
      <div class="card-footer">${button('equipment_guide',item.id,'使用说明','subtle')}${button('reserve',item.id,caption)}</div>
    </div>
  </article>`;
}
function activitiesView(){
  return `<section class="hero flow-hero" id="top">
    <div class="hero-grid" aria-hidden="true"></div>
    <div class="hero-copy">
      <h1><span class="hero-intro">你的力量，从这里开始</span> <span class="hero-title">装备共享。</span> <span class="hero-title accent-text">力量，不设限。</span></h1>
      <div class="hero-actions">
        <a class="primary" href="#sessions" data-section-link="sessions"><span>浏览活动</span><span aria-hidden="true">↓</span></a>
      </div>
    </div>
    <div class="hero-scene" aria-hidden="true"><div class="scene-ring"></div><div class="scene-ring ring-two"></div><div class="hero-muscle">${muscleArt}</div><span class="scene-word">STRONGER.</span></div>
  </section>
  <div class="motion-band" aria-hidden="true"><div>${Array.from({length:5},()=>'<span>GEAR UP</span><b>✳</b><span class="outline-word">GET STRONG</span><b>✳</b><span>TOGETHER</span><b>✳</b>').join('')}</div></div>
  <section class="home-section activity-section" id="sessions" aria-labelledby="sessions-title">
    <div class="section-heading"><h2 id="sessions-title" tabindex="-1">发现活动</h2></div>
    <div class="filters">
      <input type="search" id="search" aria-label="搜索活动" placeholder="搜索活动名称…" value="${text(search)}">
      <div class="activity-filters" role="group" aria-label="难度">${['全部','入门','轻松','进阶'].map(f=>`<button data-filter="${f}" aria-pressed="${filter===f}" class="${filter===f?'selected':''}">${f}</button>`).join('')}</div>
    </div>
    <div id="activity-results" aria-live="polite">${activityResults()}</div>
    <div id="session-pagination"></div>
  </section>
  <div class="home-section home-shortcuts">
    <section class="equipment-shortcut-card" aria-labelledby="home-equipment-title">
      <div class="equipment-shortcut">
        <span class="shortcut-icon" aria-hidden="true">${dumbbellArt}</span>
        <h2 id="home-equipment-title">健身器材</h2>
        <p class="shortcut-copy" id="home-equipment-copy">出发前请提前备好所需器材。我们提供共享器材借用服务，您可先查询可借用器材清单、熟悉使用规范，再预约合适的取件与归还时间。</p>
        <button type="button" class="shortcut-cta" data-page="equipment"><span>查看器材目录</span> <span aria-hidden="true">→</span></button>
      </div>
      <button type="button" class="khan-shortcut" data-page="coach" aria-labelledby="home-khan-title home-khan-cta" aria-describedby="home-khan-copy">
        ${khanAvatar}
        <strong id="home-khan-title">Khan 运动助手</strong>
        <span class="shortcut-copy" id="home-khan-copy">嗨，我是 Khan！第一次参加，或者想省点准备功夫？告诉我你想玩哪项运动，我来帮你理清要带什么、哪些器材可以借，以及到了现场先做哪一步。</span>
        <span class="shortcut-cta"><span id="home-khan-cta">找 Khan 带我入门</span> <span aria-hidden="true">↗</span></span>
      </button>
    </section>
  </div>
  `;
}
let gearType='';
function equipmentView(){
  const list=state.equipment.filter(e=>e.status==='active' && !e.locked && (!gearType || e.type===gearType));
  const types = new Set(state.equipment.map(item=>item.type).filter(Boolean));
  if (gearType) types.add(gearType);
  const noMatch = state.pagination?.equipment?.has_more ? '当前已加载的器材没有匹配项。可以继续加载。' : '当前没有匹配的器材。';
  return `<section class="equipment-catalog" aria-labelledby="equipment-title">
    <div class="page-title"><h1 id="equipment-title" tabindex="-1">健身器材</h1><div class="catalog-actions"><button type="button" data-page="coach">找 Khan</button>${button('reserve','','预约装备','primary')}</div></div>
    <div class="catalog-filter">${select('catalog_type','装备类型',[['','全部'],...[...types].map(type=>[type,type])],gearType)}</div>
    ${list.length?`<div class="grid equipment-grid">${list.map(e=>equipmentCard(e,'选择时段 →')).join('')}</div>`:empty(noMatch)}
    <div id="equipment-pagination"></div>
  </section>`;
}
function registrationActions(r) {
  if(r.status!=='registered') return '';
  const pending=state.cancellation_requests.find(x=>x.registration_id===r.id && x.status==='pending');
  if(pending) return badge('pending')+button('cancellation_evidence',pending.id,'补充证据');
  const left=Date.parse(r.activity_start || state.activities.find(a=>a.id===r.activity_id)?.start)-Date.now();
  if(left<=0) return '';
  return left<86400000 ? button('request_cancellation',r.id,'申请例外取消') : button('cancel_registration',r.id,'取消报名');
}
function taskRow(caption, action, id, title) {
  return `<div class="row"><span>${text(caption)}</span>${button(action,id,title)}</div>`;
}
function evidenceLinks(record) {
  return (record?.evidence_files||[]).map(id=>`<p><a href="/api/evidence?id=${id}" target="_blank" rel="noopener">查看证据图片 #${id}</a></p>`).join('');
}
let recordsSection = 'my-registrations';
const expandedRecords = new Set();
let selectedTripId;
let tripMap;
let upcomingTrips = [];

function disposeTripMap(){
  tripMap?.remove();
  tripMap = undefined;
}

function tripFocus(item){
  const canReserve = state.user.active && ['registered','checked_in'].includes(item.status);
  const tripActions = registrationActions(item);
  return `
    <p class="trip-date">${date(item.activity_start||item.created)} <span>${label(item.status)}</span></p>
    <h2 id="trip-focus-title">${userText(item.title)}</h2>
    <p class="trip-place"><span>集合地点</span><strong>${userText(item.activity_place || state.activities.find(activity=>activity.id===item.activity_id)?.place || '待确认')}</strong></p>
    <div class="trip-actions">${button('activity',item.activity_id,'活动详情','primary')}${canReserve?button('linked_reserve',item.id,'关联装备'):''}</div>
    ${tripActions?`<details class="trip-management"><summary>报名管理</summary><div class="actions">${tripActions}</div></details>`:''}
  `;
}

function tripOverview(pending){
  upcomingTrips = pending;
  const selected = pending.find(item=>item.id===selectedTripId) || pending[0];
  selectedTripId = selected?.id;
  if (!selected) return '';
  return `<section class="trip-overview" aria-labelledby="trip-overview-title">
    <div class="trip-focus-pane">
      <p id="trip-overview-title" class="trip-kicker">下一场</p>
      <div class="trip-focus" id="trip-focus" aria-live="polite">${tripFocus(selected)}</div>
    </div>
    ${pending.length>1?`<div class="trip-switcher" role="group" aria-label="切换即将开始的活动">${pending.map(item=>`
      <button type="button" data-trip-id="${item.id}" aria-controls="trip-focus" aria-pressed="${item.id===selectedTripId}">
        ${date(item.activity_start||item.created)}<strong>${userText(item.title)}</strong>
      </button>`).join('')}</div>`:''}
    <figure class="trip-map" aria-label="集合点地图">
      <div class="trip-map-viewport"></div>
      <div class="trip-map-caption" hidden><span>广州</span><strong data-user-content></strong></div>
      <p class="trip-map-status" role="status">正在加载集合点地图…</p>
      <div class="trip-map-controls" hidden>
        <button type="button" data-trip-zoom="1" aria-label="放大地图">+</button>
        <button type="button" data-trip-zoom="-1" aria-label="缩小地图">−</button>
      </div>
      <figcaption class="trip-map-attribution" hidden>© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a></figcaption>
    </figure>
  </section>`;
}

function setupTripMap(){
  const panel = document.querySelector('.trip-map');
  if (!panel) return;
  tripMap = window.TripMap.mount(panel,reducedMotion);
  const selected = upcomingTrips.find(item=>item.id===selectedTripId);
  tripMap.show(selected?.activity_place || state.activities.find(item=>item.id===selected?.activity_id)?.place);
}

function selectTrip(id){
  const selected = upcomingTrips.find(item=>item.id===id);
  if (!selected || id===selectedTripId) return;
  selectedTripId = id;
  document.querySelector('#trip-focus').innerHTML = tripFocus(selected);
  document.querySelectorAll('[data-trip-id]').forEach(button=>{
    button.setAttribute('aria-pressed',String(Number(button.dataset.tripId)===id));
  });
  tripMap?.show(selected.activity_place || state.activities.find(item=>item.id===selected.activity_id)?.place);
}

let selectedLoanId;
let equipmentHistoryOpen = false;
let equipmentLoans;

const loanTitle = loan=>loan.handover?.name || loan.equipment_name;
const loanStatusText = loan=>({
  pending_inspection:'已交回待验收',
  completed:'已验收',
  cancelled:loan.cancellation_reason==='pickup_timeout'?'超时未取 · 已取消':'已取消'
}[loan.phase] || label(loan.phase));

function loanDuration(milliseconds){
  const minutes = Math.max(1, Math.ceil(milliseconds/60000));
  return I18n.language==='en'
    ? (minutes < 60 ? `${minutes} min` : `${Math.floor(minutes/60)} h ${minutes%60} min`)
    : (minutes < 60 ? `${minutes} 分钟` : `${Math.floor(minutes/60)} 小时 ${minutes%60} 分钟`);
}

function loanOutcome(loan){
  const returnTiming = loan.return_timing==='late'
    ? `<span>迟还</span> ${loanDuration(Date.parse(loan.received)-Date.parse(loan.end))}`
    : loan.return_timing==='on_time' ? '<span>按时归还</span>' : loan.phase==='completed' ? '<span>历史记录未注明交回时间</span>' : '';
  const condition = {good:'完好',damaged:'验收发现损坏'}[loan.condition];
  const damage = loan.violations?.damage;
  const damageStatus = {pending:'损坏责任待核定',effective:'损坏责任已核定',revoked:'损坏违规已撤销'}[damage?.status];
  return [returnTiming,condition && `<span>${condition}</span>`,damageStatus && `<span>${damageStatus}</span>`,
    loan.damage_reported && !loan.returned && '<span>已报告损坏，待核查</span>',
    loan.violations?.overdue?.status==='revoked' && '<span>逾期记录已撤销</span>'].filter(Boolean).join(' · ');
}

function loanKeyTime(loan){
  const timings = {
    reserved:['取用截止',loan.pickup_deadline], borrowed:['应还时间',loan.end],
    overdue:['应还时间',loan.end], pending_inspection:['实际交回',loan.received],
    completed:loan.return_timing ? ['实际交回',loan.received] : ['验收完成',loan.returned],
    cancelled:['原约定取用',loan.start]
  };
  const [caption,value] = timings[loan.phase] || [];
  return value ? `<span>${caption}</span> ${date(value)}` : '';
}

function loanProgress(loan){
  const steps = [['预约',loan.created],['借出',loan.borrowed],['交回',loan.received],['验收',loan.returned]];
  const current = loan.phase==='cancelled'?-1:steps.findIndex(([,time])=>!time);
  return `<ol class="loan-progress" aria-label="交接进度">${steps.map(([name,time],index)=>`
    <li ${index===current?'aria-current="step"':''} class="${time?'is-done':''}"><span>${name}</span>
      <small>${time?date(time):`<span>${loan.phase==='cancelled'?'未办理':'待登记'}</span>`}</small></li>`).join('')}</ol>`;
}

function loanBatchSummary(group){
  if (group.total===1) return '';
  const counts = Object.entries(group.counts).map(([status,count])=>`<span>${label(status)} ${count}</span>`);
  if (group.partial_cancelled) counts.push(`<span>部分取消</span> ${group.counts.cancelled}`);
  if (group.partial_borrowed) counts.push(`<span>部分借出</span> ${(group.counts.overdue||0)+(group.counts.pending_inspection||0)+(group.counts.borrowed||0)}`);
  return `<p class="loan-batch-summary"><strong>${label(group.status)}</strong> · ${counts.join(' · ')}</p>`;
}

function loanMemberRows(group,selectedId){
  return group.items.map(loan=>`<li class="loan-row">
    <div><strong>${userText(loanTitle(loan))}</strong><p><span>${loanStatusText(loan)}</span> ${loanKeyTime(loan)}</p>
      ${loanOutcome(loan)?`<p>${loanOutcome(loan)}</p>`:''}</div>
    ${selectedId!==undefined?`<button type="button" data-loan-select="${loan.id}" aria-pressed="${loan.id===selectedId}">查看这件</button>`
      :button('loan_detail',loan.id,'交接详情','subtle')}
  </li>`).join('');
}

function loanFocus(group,loan,serverTime){
  const next = {
    reserved:['请按约到场取用','到现场出示预约，由负责器材的领队核验并确认借出。'],
    borrowed:['请按时归还器材','把实物交给领队，由领队登记交回与验收。'],
    overdue:['请尽快归还器材','把实物交给领队，由领队登记交回与验收。'],
    pending_inspection:['等待领队验收','实物已交回，领队完成验收后会更新结果。'],
    completed:['此件已验收','可查看交回时间和验收结果。'],
    cancelled:['此件已取消','可查看原约定和取消原因。']
  }[loan.phase];
  if (loan.phase==='reserved') {
    const serverNow = Date.parse(serverTime);
    if (serverNow >= Date.parse(loan.pickup_deadline)) {
      next[0] = '已过取用截止';
      next[1] = '取用窗口已结束，系统将更新预约状态。';
    } else if (serverNow >= Date.parse(loan.start)) next[0] = '现在可以到场取用';
  }
  const overdue = loan.phase==='overdue' && Date.parse(serverTime)>Date.parse(loan.end)
    ? `<p class="loan-overdue"><span>已逾期</span> ${loanDuration(Date.parse(serverTime)-Date.parse(loan.end))}</p>` : '';
  return `<section class="loan-focus" data-loan-phase="${loan.phase}" aria-labelledby="loan-focus-title">
    <div class="loan-focus-body">
      <div><p class="loan-kicker"><span>下一步</span> · <span>${next[0]}</span></p>
        <h2 id="loan-focus-title">${userText(loanTitle(loan))}</h2>
        <p class="loan-key-time">${loanKeyTime(loan)}</p>
        ${loan.phase==='reserved'?`<p class="loan-secondary-time"><span>约定取用</span> ${date(loan.start)} · <span>应还时间</span> ${date(loan.end)}</p>`:''}
        ${overdue}<p class="loan-address">${userText(loan.handover?.place || '交接地点待确认')}</p>
        <p class="loan-guidance">${next[1]}</p>
        ${loan.risk?`<p class="loan-risk">${userText(loan.risk)}</p>`:''}
        ${loanOutcome(loan)?`<p class="loan-outcome">${loanOutcome(loan)}</p>`:''}
        <div class="actions">${button('loan_detail',loan.id,'查看交接信息','primary')}
          ${state.user.active && ['borrowed','overdue','pending_inspection'].includes(loan.phase) && !loan.damage_reported?button('report_damage',loan.id,'报告损坏','subtle'):''}
        </div>
      </div>
      ${loanProgress(loan)}
    </div>
    ${group.total>1?`<div class="loan-members">${loanBatchSummary(group)}<ul>${loanMemberRows(group,loan.id)}</ul></div>`:''}
  </section>`;
}

function loanGroupRow(group,view){
  const loan = group.items.find(item=>item.id===group.focus_id);
  if (group.total>1) {
    const title = `<span>批量预约</span> · ${group.total} <span>件器材</span>`;
    return view==='active'
      ? `<li class="loan-row"><div><strong>${title}</strong>${loanBatchSummary(group)}</div>
          <button type="button" data-loan-select="${loan.id}">查看这一批</button></li>`
      : `<li><details class="loan-history-batch"><summary><strong>${title}</strong> · <span>${label(group.status)}</span></summary>
          ${loanBatchSummary(group)}<ul>${loanMemberRows(group)}</ul></details></li>`;
  }
  return `<li class="loan-row"><div><strong>${userText(loanTitle(loan))}</strong>
      <p><span>${loanStatusText(loan)}</span> ${loanOutcome(loan)?`· ${loanOutcome(loan)}`:''}</p>
      <p>${loanKeyTime(loan)}</p>${loan.risk?`<p class="loan-risk">${userText(loan.risk)}</p>`:''}</div>
    ${view==='active'?`<button type="button" data-loan-select="${loan.id}">查看这件</button>`:button('loan_detail',loan.id,'交接详情','subtle')}</li>`;
}

function renderEquipmentLoans(view){
  const list = equipmentLoans[view];
  const host = equipmentLoans.root.querySelector(`[data-loan-view="${view}"]`);
  const more = list.pagination.has_more ? `<button type="button" data-loan-more="${view}">加载更多</button>` : '';
  if (view==='history') {
    host.innerHTML = list.groups.length ? `<ul class="loan-list">${list.groups.map(group=>loanGroupRow(group,view)).join('')}</ul>${more}`
      : '<p class="muted">还没有借还历史</p>';
    return;
  }
  const group = list.groups.find(group=>group.items.some(loan=>loan.id===selectedLoanId)) || list.groups[0];
  if (!group) {
    host.innerHTML = `<section class="loan-empty"><h2>当前没有待取用或归还的器材</h2>
      ${state.user.active?'<button type="button" class="primary" data-page="equipment">去看可借器材</button>':''}</section>`;
    return;
  }
  const loan = group.items.find(loan=>loan.id===selectedLoanId) || group.items.find(loan=>loan.id===group.focus_id);
  selectedLoanId = loan.id;
  const otherGroups = list.groups.filter(item=>item!==group);
  host.innerHTML = loanFocus(group,loan,list.server_time) + (otherGroups.length || more
    ? `<section class="loan-other"><h2>其他借还</h2><ul class="loan-list">${otherGroups.map(item=>loanGroupRow(item,view)).join('')}</ul>${more}</section>` : '');
}

async function loadEquipmentLoans(view, append=false){
  const pageData = equipmentLoans;
  const host = pageData.root.querySelector(`[data-loan-view="${view}"]`);
  if (host.getAttribute('aria-busy')==='true') return;
  const previous = pageData[view];
  const offset = append ? previous.pagination.offset + previous.pagination.limit : 0;
  host.setAttribute('aria-busy','true');
  const trigger = host.querySelector('[data-loan-more]');
  if (trigger) trigger.disabled = true;
  try {
    const result = await api(`my-equipment?view=${view}&offset=${offset}`);
    if (pageData!==equipmentLoans || !host.isConnected) return;
    pageData[view] = result;
    if (append) {
      const groups = new Map(previous.groups.map(group=>[group.id,group]));
      result.groups.forEach(group=>groups.set(group.id,group));
      result.groups = [...groups.values()];
    }
    renderEquipmentLoans(view);
    if (pageData.restoreScroll!==undefined && pageData.active && (!equipmentHistoryOpen || pageData.history)) {
      window.scrollTo({top:pageData.restoreScroll,behavior:'instant'});
      delete pageData.restoreScroll;
    }
    if (append) (host.querySelector('[data-loan-more], .loan-row button') || host).focus({preventScroll:true});
  } catch (error) {
    if (pageData!==equipmentLoans || !host.isConnected) return;
    if (append) toast(error.message);
    else host.innerHTML = `<p role="alert">暂时无法加载借还记录</p><button type="button" data-loan-retry="${view}">重试</button>`;
  } finally {
    host.removeAttribute('aria-busy');
    if (trigger?.isConnected) trigger.disabled = false;
  }
}

function mountEquipmentLoans(){
  const root = document.querySelector('#my-equipment');
  if (!root) {
    equipmentLoans = undefined;
    return;
  }
  equipmentLoans = {root};
  loadEquipmentLoans('active');
  if (equipmentHistoryOpen) loadEquipmentLoans('history');
}

function showLoanDetail(id){
  const loan = [equipmentLoans?.active,equipmentLoans?.history].flatMap(view=>view?.groups || [])
    .flatMap(group=>group.items).find(loan=>loan.id===id);
  if (!loan) return;
  const reason = {pickup_timeout:'超时未取，预约已取消，时段已释放。',user_cancelled:'用户主动取消预约。',
    activity_cancelled:'关联活动或报名取消，未借出的器材预约已取消。',handover_cancelled:'交付异常，预约已取消。'
  }[loan.cancellation_reason] || '历史记录未注明取消原因';
  const times = [
    ['约定取用',loan.start],['取用截止',loan.pickup_deadline],['应还时间',loan.end],['实际借出',loan.borrowed],
    ['实际交回',loan.received],['交回录入时间',loan.received_logged],['验收完成',loan.returned],['取消时间',loan.cancelled_at]
  ];
  dialog('交接详情',`<div class="loan-detail"><h3>${userText(loanTitle(loan))}</h3>
    <p><span>${loanStatusText(loan)}</span> ${loanOutcome(loan)?`· ${loanOutcome(loan)}`:''}</p>
    <dl class="detail-list"><dt>交接地点</dt><dd>${userText(loan.handover?.place || '交接地点待确认')}</dd>
      <dt>预约</dt><dd>#${loan.id} · ${loan.registration_id?`<span>关联报名</span> #${loan.registration_id}`:'<span>独立预约</span>'}</dd>
      ${loan.handover?.asset?`<dt>资产编号</dt><dd>${text(loan.handover.asset)}</dd>`:''}
      ${times.filter(([name,value])=>value && (name!=='实际交回' || loan.received_logged || loan.phase==='pending_inspection'))
        .map(([name,value])=>`<dt>${name}</dt><dd>${date(value)}</dd>`).join('')}
    </dl>
    ${loan.phase==='cancelled'?`<p class="loan-cancellation-reason">${reason}</p>`:''}${loan.risk?`<p class="loan-risk">${userText(loan.risk)}</p>`:''}
    ${loan.note?`<p class="muted">${userText(loan.note)}</p>`:''}
    ${evidenceLinks(loan)}
    <div class="actions">
      ${loan.phase==='reserved'?button('cancel_reservation',id,'取消预约'):''}
      ${loan.replacement && state.user.active?button('accept_replacement',loan.replacement.id,'处理换装提议'):''}
      ${loan.borrowed?button('reservation_evidence',id,'补充归还证据'):''}
      ${loan.violations?.overdue || loan.violations?.damage?'<button type="button" data-loan-credit>信用与申诉</button>':''}
    </div></div>`,null);
}

function disclosure(id, body, open=false){
  return `<div class="disclosure" id="${id}" ${open?'':'inert'}><div>${body}</div></div>`;
}

function recordRow({id, title, status, time, deadline, primary, details, alwaysExpanded=false}){
  return `<li class="timeline-row">
    <div class="timeline-main">
      <div class="timeline-text"><h3>${userText(title)}</h3><p>${time} ${badge(status)}</p>${deadline?`<p class="timeline-deadline">${deadline}</p>`:''}</div>
      <div class="timeline-controls">${primary}${alwaysExpanded?'':`<button type="button" data-record-expand="${id}" aria-controls="${id}" aria-expanded="${expandedRecords.has(id)}">
        <span class="show-more">展开</span><span class="show-less">收起</span>
      </button>`}</div>
    </div>
    ${alwaysExpanded?`<div class="timeline-details">${details}</div>`:disclosure(id,details,expandedRecords.has(id))}
  </li>`;
}

function recordsView(){
  const isEquipment = recordsSection==='my-equipment';
  const byUser = state.registrations.filter(item=>item.user_id===state.user.id);
  const current = Date.now();
  const timeOf = item=>Date.parse(item.activity_start||item.created);
  const isPending = item=>item.status==='registered' && timeOf(item)>current;
  const isHistory = item=>['completed','cancelled'].includes(item.status) || Date.parse(item.activity_end||item.activity_start||item.created)<=current;
  const pending = byUser.filter(isPending).sort((a,b)=>timeOf(a)-timeOf(b));
  const underway = byUser.filter(item=>!isPending(item)&&!isHistory(item)).sort((a,b)=>timeOf(a)-timeOf(b));
  const history = byUser.filter(item=>!isPending(item)&&isHistory(item)).sort((a,b)=>timeOf(b)-timeOf(a));
  const renderRow = (item, alwaysExpanded = false)=>{
    const canReserve = state.user.active && ['registered','checked_in'].includes(item.status);
    return recordRow({
      id:'registration-'+item.id, title:item.title, status:item.status, alwaysExpanded,
      time:date(item.activity_start||item.created),
      primary:button('activity',item.activity_id,'活动详情'),
      details:`<p class="muted"><span>报名时间</span> ${date(item.created)} ${item.activity_end?`· <span>活动结束</span> ${date(item.activity_end)}`:''}</p>
        <div class="actions">${registrationActions(item)}${canReserve?button('linked_reserve',item.id,'关联装备','primary'):''}</div>`,
    });
  };
  return `<section class="activity-workspace" aria-labelledby="records-title">
    <h1 id="records-title" tabindex="-1">我的行程</h1>
    <nav class="view-tabs" aria-label="我的行程">
      <a href="#my-registrations" data-section-link="my-registrations" ${!isEquipment?'aria-current="true"':''}>活动报名</a>
      <a href="#my-equipment" data-section-link="my-equipment" ${isEquipment?'aria-current="true"':''}>器材借还</a>
    </nav>
    ${isEquipment?`<div id="my-equipment" class="equipment-loans records-timeline" tabindex="-1">
      <div data-loan-view="active" tabindex="-1"><p role="status">正在加载借还记录…</p></div>
      <details class="loan-history" ${equipmentHistoryOpen?'open':''}><summary>历史记录</summary>
        <div data-loan-view="history" tabindex="-1"><p role="status">正在加载借还记录…</p></div>
      </details>
    </div>`:`<div id="my-registrations" class="records-timeline" tabindex="-1">
      ${tripOverview(pending)}
      ${underway.length?`<section><h2>进行中</h2><ol>${underway.map(item=>renderRow(item)).join('')}</ol></section>`:''}
      ${history.length?`<details class="trip-history"><summary><span>历史记录</span> <span class="muted">${history.length}</span></summary><ol>${history.map(item=>renderRow(item,true)).join('')}</ol></details>`:''}
      ${byUser.length?'':'<p class="muted">还没有报名记录，去发现一场活动吧。</p>'}
      <div id="records-pagination"></div>
    </div>`}
  </section>`;
}

let messageSection = 'inbox';
let unreadOnly = false;
let selectedMessage = null;
let messageSettingsOpen = false;
let linkedViolationId = null;
const notificationTitles = {
  'booking.timeout':'预约取用超时', 'booking.cancelled':'预约已取消', 'booking.borrowed':'器材已借出',
  'booking.returned':'器材已归还', 'loan.overdue':'器材逾期未还', 'booking.risk':'器材预约提醒',
  'booking.link_cancelled':'关联预约已取消', 'booking.link_return':'关联器材归还提醒',
  'violation.created':'违规记录', 'violation.reviewed':'违规核定', 'violation.revoked':'违规已撤销', 'activity.approved':'活动审核通过',
  'activity.rejected':'活动审核驳回', 'activity.cancelled':'活动取消或中止',
  'registration.cancelled':'报名已取消', 'cancellation.reviewed':'例外取消处理结果', 'capacity.reviewed':'名额调整结果',
  'equipment.changed':'器材状态更新', 'appeal.reviewed':'申诉处理结果',
  'responsibility.transferred':'责任移交', 'credit.restricted':'信用限制', 'account.changed':'账号状态更新'
};

function notificationBadgeCount(){
  return state.important_unread+(state.reminder_preference?state.other_unread:0);
}

function notificationText(message){
  return `<span data-notification="${text(message.message_key||'legacy.text')}" data-params="${text(message.message_params||'{}')}" data-fallback="${text(message.message)}">${text(message.message)}</span>`;
}

function notificationCreditLink(message){
  if(message.message_key==='credit.restricted')return button('message_credit','','查看信用状态');
  if(!['violation.created','violation.reviewed','violation.revoked','appeal.reviewed'].includes(message.message_key))return '';
  let id;
  try{id=Number(JSON.parse(message.message_params)?.id);}catch{return '';}
  if(message.message_key==='appeal.reviewed'){
    id=state.appeals.find(appeal=>appeal.id===id && appeal.user_id===state.user.id)?.violation_id;
  }
  return state.violations.some(v=>v.id===id && v.user_id===state.user.id)
    ?button('message_credit',id,'定位信用记录'):'';
}

function inboxView(){
  const items = state.notifications.filter(item=>!unreadOnly || !item.read)
    .sort((a,b)=>Date.parse(b.created)-Date.parse(a.created)||b.id-a.id);
  const important = items.filter(item=>item.important&&!item.read);
  const other = items.filter(item=>!item.important||item.read);
  return `<section class="inbox-list" aria-label="站内通知">
      <div class="inbox-filters" role="group" aria-label="消息筛选">
        <button type="button" data-unread="all" aria-pressed="${!unreadOnly}">全部</button>
        <button type="button" data-unread="unread" aria-pressed="${unreadOnly}">未读</button>
      </div>
      ${important.length?`<h2 class="inbox-group-title inbox-priority">重要未读</h2><ul>${important.map(inboxRow).join('')}</ul>`:''}
      ${other.length||state.other_unread? `<div class="inbox-group-heading">
        <h2 class="inbox-group-title">其他消息</h2>
        ${state.other_unread?button('read_other_notifications','','一键已读','subtle'):''}
      </div>${other.length?`<ul>${other.map(inboxRow).join('')}</ul>`:''}`:''}
      ${items.length?'':`<p class="muted inbox-empty">${unreadOnly?'当前已加载的消息中没有未读消息。':'暂时没有新消息'}</p>`}
      <div id="messages-pagination"></div>
    </section>`;
}

function inboxRow(item){
  const open = item.id===selectedMessage;
  const title = notificationTitles[item.message_key];
  const actions = open ? (item.read?'':button('read_notification',item.id,'标记已读','primary'))+notificationCreditLink(item) : '';
  return `<li class="inbox-entry${open?' is-open':''}">
    <button type="button" class="inbox-item ${item.read?'':'is-unread'}" data-message-id="${item.id}"
      aria-expanded="${open}" aria-controls="inbox-message-${item.id}">
      <span class="inbox-dot" aria-hidden="true"></span><span class="visually-hidden">${item.read?'已读':'未读'}</span>
      <span class="inbox-summary">
        ${title||open?`<strong>${title||'站内通知'}</strong>`:''}
        ${open?'':notificationText(item)}
      </span>
      <span class="inbox-time">${date(item.created)}</span><span class="inbox-caret" aria-hidden="true"></span>
    </button>
    <div class="inbox-detail" id="inbox-message-${item.id}" ${open?'':'hidden'}>
      ${open?`<p class="inbox-body">${notificationText(item)}</p>
        ${actions?`<div class="actions">${actions}</div>`:''}`:''}
    </div>
  </li>`;
}

function creditView(){
  const restrictions=(state.active_restrictions||[]).filter(r=>Date.parse(r.end)>Date.now());
  const violations=state.violations.filter(v=>v.user_id===state.user.id)
    .sort((a,b)=>Number(b.status==='effective')-Number(a.status==='effective')||Date.parse(b.event_time)-Date.parse(a.event_time)||b.id-a.id);
  return `<section class="credit-feed" aria-labelledby="credit-title">
    <div class="credit-standing ${restrictions.length?'is-restricted':''}">
      <h2 id="credit-title" tabindex="-1">${restrictions.length?'新增报名与预约受限':'信用状态正常'}</h2>
      ${restrictions.map(r=>`<p>${date(r.start)} — ${date(r.end)}</p>`).join('')}
      <p>${restrictions.length?'归还、查询和申诉仍可办理。':'当前没有生效的信用限制。'}</p>
    </div>
    <h3>违规记录与申诉</h3>
    ${violations.length?`<ul>${violations.map(v=>`<li class="credit-record" id="credit-record-${v.id}"
      ${v.id===linkedViolationId?'data-linked':''} tabindex="-1">
      <div><strong>${label(v.kind)}</strong> ${badge(v.status)}<p class="muted">${date(v.event_time)}</p></div>
      ${button('violation_detail',v.id,'查看违规详情')}
      ${v.status==='effective'&&!v.read_at?'<p class="small muted credit-note">首次查看完整详情后开始计算 7 天申诉期。</p>':''}
      ${state.appeals.filter(a=>a.violation_id===v.id && a.user_id===state.user.id).map(a=>
        a.decision?`<details class="credit-appeal"><summary><span>申诉结果</span> ${badge(a.status)}</summary>
          <p>${userText(a.decision)}</p></details>`
          :`<div class="credit-appeal"><span>申诉</span> ${badge(a.status)}</div>`).join('')}
      </li>`).join('')}</ul>`
      :'<p class="muted">暂无违规记录，请继续文明参与。</p>'}
    <div id="messages-pagination"></div>
  </section>`;
}

function messagesView(){
  return `<section class="messages-workspace" aria-labelledby="messages-title">
    <div class="workspace-title"><h1 id="messages-title" tabindex="-1">消息与信用</h1>
      <details id="message-settings" ${messageSettingsOpen?'open':''}><summary>设置与查询</summary>
        <div class="actions">${state.user.active?button('contact_settings','','验证备用联系方式')+
          button('reminder_preference','',state.reminder_preference?'关闭普通提醒':'开启普通提醒'):''}
          ${button('operation_lookup','','查询操作结果')}</div>
      </details>
    </div>
    <div class="view-tabs" role="group" aria-label="消息与信用">
      <button type="button" data-message-section="inbox" aria-pressed="${messageSection==='inbox'}">站内通知</button>
      <button type="button" data-message-section="credit" aria-pressed="${messageSection==='credit'}">信用与申诉</button>
    </div>
    ${messageSection==='inbox'?inboxView():creditView()}
  </section>`;
}
const workspaces = {
  leader:{section:'handover', selected:null, detail:false},
  admin:{section:'reviews', selected:null, detail:false}
};
const narrowWorkspace = window.matchMedia('(max-width: 760px)');

function workspaceView(role,title,sections,header=''){
  const selection = workspaces[role];
  const section = sections.find(item=>item.id===selection.section) || sections[0];
  const item = section.items.find(item=>item.key===selection.selected) || section.items[0];
  const photo = item?.photo;
  selection.selected = item?.key;
  if (!item) selection.detail = false;
  return `<section class="operations-workspace" data-operations="${role}" aria-labelledby="operations-title">
    <div class="workspace-title"><h1 id="operations-title" tabindex="-1">${title}</h1>${header}</div>
    <div class="view-tabs operations-tabs" role="group" aria-label="${title}">${sections.map(entry=>
      `<button type="button" data-workspace-section="${entry.id}" aria-pressed="${entry===section}">
        <span>${entry.label}</span> <small>${entry.items.length}</small></button>`).join('')}</div>
    <div class="operations-split ${selection.detail?'operations-detail-open':''}">
      ${section.tools||''}
      <section class="operations-queue" aria-labelledby="operations-queue-title">
        <h2 id="operations-queue-title" tabindex="-1">${section.queueTitle||section.label}</h2>
        ${section.controls||''}
        ${section.items.length?`<ul>${section.items.map(entry=>`<li><button type="button" class="operations-item"
          data-workspace-item="${entry.key}" ${entry===item?'aria-current="true" data-flip-id="operations-selection"':''}>
          <strong>${entry.title}</strong><span>${entry.subtitle}</span></button></li>`).join('')}</ul>`
          :`<p class="operations-empty">${section.empty||'暂无待处理事项'}</p>`}
      </section>
      <section class="operations-detail${photo?' operations-detail-with-photo':''}" aria-label="事项详情">
        ${photo?listingPhoto(photo,item.photoKind):''}
        ${item?`<button type="button" class="operations-back" data-workspace-back>返回队列</button>
          <div class="operations-detail-content">
            <h2 id="operations-detail-title" tabindex="-1">${item.title}</h2>
            <p class="operations-detail-meta">${item.subtitle}</p>${item.details()}
          </div>`:'<p class="operations-empty">当前队列没有记录</p>'}
      </section>
    </div>
  </section>`;
}

function redrawWorkspace(selector, animate=false){
  const content = document.querySelector('#content');
  const snapshot = animate && !reducedMotion.matches && !narrowWorkspace.matches && window.Flip
    ? Flip.getState(content.querySelectorAll('[data-flip-id="operations-selection"]')) : null;
  content.innerHTML = page==='leader'?leaderView():adminView();
  mountPagination();
  const focus = content.querySelector(selector) || content.querySelector('#operations-queue-title');
  focus?.focus({preventScroll:true});
  const selected = content.querySelector('[data-flip-id="operations-selection"]');
  if (snapshot && selected) Flip.from(snapshot,{targets:selected,duration:.32,ease:'power2.out',scale:true});
  if (animate && window.gsap && !reducedMotion.matches) {
    gsap.from(content.querySelector('.operations-detail h2'),{opacity:.65,x:8,duration:.22,clearProps:'transform,opacity'});
  }
}

let handoverFilter = 'all';
const handoverPhases = {overdue:0,pending_inspection:1,borrowed:2,reserved:3};
const handoverPhase = loan=>loan.pending_inspection?'pending_inspection':loan.status;

function leaderHandover(loan){
  const phase = handoverPhase(loan);
  const now = Date.parse(state.server_time) || Date.now();
  const cutoff = Date.parse(loan.pickup_deadline || loan.end);
  const pickupOpen = !loan.term_issue && now>=Date.parse(loan.start) && now<cutoff;
  const actions = {
    reserved:[pickupOpen?button('borrow',loan.id,'确认借出','primary'):'',button('flag_equipment_terms',loan.id,'标记交接异常','subtle')],
    borrowed:[button('receive_return',loan.id,'登记实物交回','primary')],
    overdue:[button('receive_return',loan.id,'登记实物交回','primary')],
    pending_inspection:[button('return',loan.id,'归还验收','primary'),button('receive_return',loan.id,'更正交回时间','subtle')]
  }[phase] || [];
  if (Object.hasOwn(handoverPhases,phase)) actions.push(button('reservation_contact',loan.id,'业务联系','subtle'));
  if (phase==='completed') actions.push(button('receive_return',loan.id,'更正交回时间','subtle'));
  return `<p>${loan.handover?.place?userText(loan.handover.place):''}</p>
    <p class="meta">${badge(phase)} <span>预约</span> #${loan.id} ·
      ${loan.registration_id?`<span>关联报名 #</span>${loan.registration_id}`:'<span>独立预约</span>'}</p>
    <p><span>约定取用</span> ${date(loan.start)} · <span>应还时间</span> ${date(loan.end)}</p>
    ${loan.pickup_deadline?`<p><span>取用截止</span> ${date(loan.pickup_deadline)}</p>`:''}
    ${phase==='reserved' && !pickupOpen && !loan.term_issue?`<p class="muted">${now<cutoff?'尚未到约定取用时间':'已过取用截止'}</p>`:''}
    ${loan.risk?`<p class="warning notice">${userText(loan.risk)}</p>`:''}
    ${loanProgress({...loan,phase})}
    ${loan.received_logged?`<p class="meta"><span>交回录入时间</span> ${date(loan.received_logged)}</p>`:''}
    <div class="actions">${actions.join('')}</div>${loan.note?`<p class="muted">${userText(loan.note)}</p>`:''}`;
}

function leaderView(){
  const mine = state.activities.filter(a=>a.owner_id===state.user.id);
  const owned = state.equipment.filter(e=>e.owner_id===state.user.id);
  const bookings = state.reservations.filter(r=>r.owner_id===state.user.id);
  const dueSoon = new Set((state.due_soon||[]).map(r=>r.id));
  const filtered = bookings.filter(r=>handoverFilter==='history'
    ? !Object.hasOwn(handoverPhases,handoverPhase(r))
    : handoverFilter==='soon'?dueSoon.has(r.id)
    : handoverFilter==='overdue'?handoverPhase(r)==='overdue'
    : Object.hasOwn(handoverPhases,handoverPhase(r)))
    .sort((a,b)=>(handoverPhases[handoverPhase(a)]??4)-(handoverPhases[handoverPhase(b)]??4)
      || Date.parse(a.pickup_deadline||a.end)-Date.parse(b.pickup_deadline||b.end) || a.id-b.id);
  const handovers = filtered.map(r=>({key:'handover-'+r.id,title:userText(loanTitle(r)),
    subtitle:`<span>${label(handoverPhase(r))}</span> · ${userText(r.user_name)} · ${date(r.pickup_deadline||r.end)}`,
    details:()=>leaderHandover(r)}));
  const current = Date.parse(state.server_time) || Date.now();
  const activityItems = [...mine].sort((a,b)=>
    (Date.parse(a.end)<=current)-(Date.parse(b.end)<=current) || Date.parse(a.start)-Date.parse(b.start) || a.id-b.id
  ).map(a=>({key:'activity-'+a.id,title:userText(a.title),
    photo:activityPhoto(a),photoKind:'activity',
    subtitle:`${date(a.start)} · <span>${label(a.status)}</span> · ${a.enrolled}/${a.capacity}`,
    details:()=>`<div class="row"><div>${a.place?userText(a.place):''}
      ${a.reason?`<p class="muted"><span>处理意见</span> ${userText(a.reason)}</p>`:''}</div>
      <div class="actions">${button('roster',a.id,'名单 / 签到','primary')}
        ${a.status==='draft'?button('edit_activity',a.id,'编辑')+button('submit_activity',a.id,'提交审核'):''}
        ${a.status==='published'?button('change_capacity',a.id,'调整名额'):''}
        ${a.can_unpublish?button('unpublish_activity',a.id,'下架修改'):''}
        ${!['ended','cancelled'].includes(a.status)?button('cancel_activity',a.id,'取消 / 中止','danger'):''}
        ${button('copy_activity',a.id,'复制为新草稿')}</div></div>
      ${state.cancellation_requests.filter(r=>r.activity_id===a.id&&r.status==='pending')
        .map(r=>taskRow('例外取消申请 #'+r.id,'view_cancellation',r.id,'查看申请')).join('')}`}));
  const assetItems = owned.map(e=>({key:'asset-'+e.id,title:userText(e.name),
    photo:equipmentPhoto(e),photoKind:'equipment',
    subtitle:`${userText(e.asset)} · <span>${label(e.status)}</span>`,
    details:()=>`<p>${userText(e.place)}</p><div class="actions">${button('edit_equipment',e.id,'编辑资料','primary')}
      ${e.status==='draft'||state.equipment_revisions.some(x=>x.equipment_id===e.id&&x.status==='draft')?button('submit_equipment',e.id,'提交审核'):''}
      ${['active','maintenance'].includes(e.status)?button('equipment_state',e.id,'更新状态'):''}</div>`}));
  const transfers = state.transfers.filter(t=>t.owner_id===state.user.id&&t.status==='pending').map(t=>({
    key:'transfer-'+t.id,title:`<span>责任移交</span> #${t.id}`,
    subtitle:`<span>${t.confirmed?'等待管理员批准':'等待你确认清单'}</span>`,
    details:()=>`<p>${userText(t.reason)}</p>${t.confirmed?'':button('confirm_transfer',t.id,'确认接收清单','primary')}`}));
  return workspaceView('leader','领队工作台',[
    {id:'handover',label:'待交接',items:handovers,controls:`<div class="operations-filters" role="group" aria-label="交接筛选">
      ${[['all','未完成'],['overdue','逾期未还'],['soon','未来 24 小时应还'],['history','已结束']].map(([id,caption])=>
        `<button type="button" data-handover-filter="${id}" aria-pressed="${id===handoverFilter}">${caption}</button>`).join('')}</div>`},
    {id:'activities',label:'活动',items:activityItems},
    {id:'assets',label:'器材',items:assetItems,controls:button('new_equipment','','登记装备','subtle')},
    {id:'transfer',label:'责任移交',items:transfers}
  ],button('new_activity','','创建活动','primary'));
}
function changedEquipmentFields(revision){
  const original = state.equipment.find(item=>item.id===revision.equipment_id);
  const draft = JSON.parse(revision.details);
  const fields = [['name','装备名称'],['asset','唯一资产编号'],['type','装备类型'],['description','描述'],
    ['place','交接地点'],['available_from','可服务开始'],['available_to','可服务结束'],
    ['opens','每日开放时间'],['closes','每日关闭时间']];
  const display = (key,value)=>value ? (key.startsWith('available_')?date(value):userText(value)) : '—';
  const rows = fields.filter(([key])=>!original || (original[key]||'')!==(draft[key]||''));
  return '<div class="operations-compare"><table><thead><tr><th>字段</th>'
    +(original?'<th>当前生效资料</th>':'')+'<th>待审核版本</th></tr></thead><tbody>'
    +rows.map(([key,caption])=>`<tr><th scope="row">${caption}</th>${original?`<td>${display(key,original[key])}</td>`:''}
      <td>${display(key,draft[key])}</td></tr>`).join('')+'</tbody></table></div>';
}

function dispatchTools(){
  const tools=[
    ['transfer','更换负责领队','领队交接时，将活动、器材及未完结借还一并交给接任领队。接收方确认清单后，由管理员批准。','发起移交'],
    ['set_independent_limit','设置独立预约借期','规定单独借器材最多能借多久，仅影响设置后新建的独立预约。','设置借期'],
    ['equipment_locks','暂停器材预约和借出','器材需要检查时，可临时锁定。锁定期间暂停新预约和借出，已预约未借出的用户会收到提醒。','管理锁定'],
    ['course_review','管理证据保留','记录课程复查结束时间，并在保留期届满后清理到期的证据附件。','管理证据']
  ];
  return `<section class="dispatch-tools" aria-labelledby="dispatch-tools-title">
    <div class="dispatch-tools-heading">
      <h2 id="dispatch-tools-title">调度与移交</h2>
      ${state.due_soon?.length?button('due_soon','','查看未来 24 小时应还','subtle'):''}
    </div>
    <ul>${tools.map(([action,title,description,caption])=>`<li>
      <div><h3>${title}</h3><p id="dispatch-${action}-description">${description}</p></div>
      <button type="button" data-action="${action}" aria-describedby="dispatch-${action}-description">${caption}</button>
    </li>`).join('')}</ul>
  </section>`;
}

function adminView(){
  const makeTask = (action,item,title,subtitle,description,caption,extras='',enabled=true)=>({
    key:action+'-'+item.id,title,subtitle,
    details:()=>`<div class="operations-material">${description||''}</div>
      <div class="actions">${enabled?button(action,item.id,caption,'primary'):''}${extras}</div>`
  });
  const reviewers = state.activities.filter(a=>a.status==='pending').map(a=>makeTask('review_activity',a,
    userText(a.title),`<span>活动审核</span> · ${userText(a.owner_name)} · ${date(a.start)}`,
    `<p>${userText(a.description)}</p><p>${userText(a.place)} · ${userText(a.route)}</p><p>${userText(a.safety)}</p>`,
    '审核',button('activity',a.id,'完整详情','subtle'),a.owner_id!==state.user.id&&a.submitted_by!==state.user.id));
  const equipmentRevisions = state.equipment_revisions.filter(item=>item.status==='pending');
  reviewers.push(...equipmentRevisions.map(item=>makeTask('review_equipment_revision',item,
    userText(JSON.parse(item.details).name),`<span>装备资料版本</span> #${item.id}`,
    changedEquipmentFields(item),'查看并审核','',item.submitted_by!==state.user.id)));
  reviewers.push(...state.equipment.filter(e=>e.status==='pending' && !equipmentRevisions.some(item=>item.equipment_id===e.id))
    .map(e=>makeTask('review_equipment',e,userText(e.name),`<span>器材审核</span> · ${userText(e.asset)}`,
      `<p>${userText(e.description)}</p><p>${userText(e.place)}</p><p>${date(e.available_from)} → ${date(e.available_to)}</p>`,
      '审核','',e.owner_id!==state.user.id&&e.submitted_by!==state.user.id)));
  const exceptions = [
    ...state.cancellation_requests.filter(item=>item.status==='pending').map(item=>makeTask('review_cancellation',item,
      `<span>例外取消申请</span> #${item.id}`,`<span>待处理</span> · ${date(item.created)}`,
      `<p>${userText(item.reason)}</p>${evidenceLinks(item)}`,'处理申请','',item.user_id!==state.user.id)),
    ...state.violations.filter(item=>item.status==='pending').map(item=>makeTask('review_violation',item,
      `<span>违规核定</span> · <span>${label(item.kind)}</span>`,`<span>用户</span> #${item.user_id} · ${date(item.event_time)}`,
      `<p>${userText(item.evidence)}</p>`,'核定',button('classify_violation',item.id,'违规分类','subtle'),item.user_id!==state.user.id)),
    ...state.appeals.filter(item=>item.status==='pending').map(item=>makeTask('review_appeal',item,
      `<span>申诉处理</span> #${item.id}`,`<span>违规记录</span> #${item.violation_id}`,
      `<p>${userText(item.reason)}</p>${evidenceLinks(item)}`,'裁定','',item.user_id!==state.user.id)),
    ...state.capacity_requests.filter(item=>item.status==='pending').map(item=>makeTask('review_capacity',item,
      `<span>调整活动名额</span> #${item.activity_id}`,`<span>申请人数</span> ${item.capacity}`,
      `<p>${userText(item.reason||'')}</p>`,'处理名额申请','',item.submitted_by!==state.user.id)),
    ...state.reservations.filter(item=>item.risk&&item.status==='reserved').map(item=>makeTask('propose_replacement',item,
      userText(item.equipment_name),`<span>预约交付异常</span> #${item.id}`,`<p>${userText(item.risk)}</p>`,
      '提议换装',button('cancel_reservation',item.id,'取消异常预约','subtle'))),
    ...state.replacements.filter(item=>item.status==='accepted').map(item=>makeTask('apply_replacement',item,
      `<span>用户已同意换装</span> #${item.id}`,`<span>预约</span> #${item.reservation_id}`,
      `<p><span>替代装备</span> #${item.equipment_id}</p>`,'执行换装')),
    ...state.failed_notifications.map(item=>makeTask('retry_notification',item,
      `<span>通知投递失败</span> #${item.id}`,`<span>已尝试次数</span> ${item.attempts}`,
      `<p>${userText(item.failure)}</p>`,'重试通知')),
    ...state.scheduled_failures.map((item,index)=>({
      ...makeTask('retry_task',{id:''},'<span>状态更新失败</span>',
        `<span>请求编号</span> ${text(item.request_id)}`,`<p>${userText(item.reason)}</p>`,'重试状态更新'),
      key:'retry-task-'+index
    }))
  ];
  const people = state.users.map(u=>makeTask('manage_user',u,userText(u.name),
    `<span>${label(u.role)}</span> · <span>${u.active?'启用':'停用'}</span>`,`<p><span>用户</span> #${u.id}</p>`,
    '管理权限','',u.role!=='admin'));
  const transfers = state.transfers.filter(item=>item.status==='pending').map(item=>makeTask('approve_transfer',item,
    `<span>责任移交</span> #${item.id}`,`<span>${item.confirmed?'等待管理员批准':'等待接收人确认'}</span>`,
    `<p>${userText(item.reason)}</p>`,'审批移交','',item.confirmed));
  const schedule = state.activities.filter(a=>['published','running'].includes(a.status)).map(a=>({
    key:'cancel_activity-'+a.id,title:userText(a.title),subtitle:`<span>${label(a.status)}</span> · ${date(a.start)}`,
    photo:activityPhoto(a),photoKind:'activity',
    details:()=>`<p>${userText(a.place)}</p><div class="actions">${button('cancel_activity',a.id,'取消 / 中止活动','danger')}</div>`
  }));
  return workspaceView('admin','管理控制台',[
    {id:'reviews',label:'待审核',items:reviewers},
    {id:'exceptions',label:'业务异常',items:exceptions},
    {id:'people',label:'人员与权限',items:people,controls:button('create_admin','','创建管理员')},
    {id:'dispatch',label:'调度与移交',queueTitle:'活动与移交记录',items:[...transfers,...schedule],tools:dispatchTools()}
  ]);
}

let auditFilters={},auditOffset=0,auditMode='weekly',auditRequest=0,auditChart,chartLibrary;

function auditView(){
  return `<section class="audit-workspace" aria-labelledby="audit-title">
    <div class="page-title workspace-title"><h1 id="audit-title">审计与统计</h1>
      ${button('audit_query','','查询操作审计','subtle')}</div>
    <div class="view-tabs" role="group" aria-label="审计视图">
      ${[['weekly','本周统计'],['monthly','本月统计'],['audit_log','操作审计']].map(([id,title])=>
        `<button type="button" data-action="${id}" aria-pressed="${id===auditMode}">${title}</button>`).join('')}
    </div>
    <p id="audit-status" class="meta" role="status"></p>
    <div id="report" aria-busy="true"></div>
  </section>`;
}

function statisticsRange(mode){
  const start=new Date(Date.now()+8*3600000);
  start.setUTCHours(0,0,0,0);
  if(mode==='weekly')start.setUTCDate(start.getUTCDate()-(start.getUTCDay()+6)%7);
  else start.setUTCDate(1);
  const end=new Date(start);
  if(mode==='weekly')end.setUTCDate(end.getUTCDate()+7);
  else end.setUTCMonth(end.getUTCMonth()+1);
  return [start,end].map(value=>new Date(value.getTime()-8*3600000).toISOString());
}

function statisticsReport(stats,from,to){
  const metrics=['成功报名人次','其中已取消报名'];
  return `<div class="audit-statistics">
    <section class="audit-overview" aria-labelledby="audit-report-title">
      <p class="meta"><span>北京时间</span> ${date(from)} → ${date(to)} <span>（不含终点）</span></p>
      <h2 id="audit-report-title" tabindex="-1">活动报名</h2>
      <div class="audit-comparison">
        <dl class="audit-figures">${metrics.map(name=>`<div><dt>${name}</dt><dd>${stats[name]}</dd></div>`).join('')}</dl>
        <div class="audit-plot" hidden aria-hidden="true"><canvas></canvas></div>
      </div>
      <p class="muted">已取消的报名计入成功报名总数。</p>
    </section>
    <section class="audit-metrics" aria-labelledby="audit-metrics-title">
      <h2 id="audit-metrics-title">统计明细</h2>
      <table aria-labelledby="audit-metrics-title"><tbody>
        ${Object.entries(stats).map(([name,count])=>`<tr><th scope="row">${text(name)}</th><td>${count}</td></tr>`).join('')}
      </tbody></table>
      <p class="small muted">发布按首次发布时间；报名按成功记录（含后来取消）；借还按完成时间；违规按发生时间且当前生效。</p>
    </section>
  </div>`;
}

async function mountAuditChart(report,stats,current){
  chartLibrary ||= new Promise((resolve,reject)=>{
    const script=document.createElement('script');
    script.src='/vendor/chart.umd.min.js';
    script.onload=()=>resolve(window.Chart);
    script.onerror=()=>{script.remove();reject(new Error('Chart.js'));};
    document.head.append(script);
  });
  try{
    const Chart=await chartLibrary;
    const plot=report.querySelector('.audit-plot');
    if(!current() || !plot)return;
    plot.hidden=false;
    const totals=[stats['成功报名人次'],stats['其中已取消报名']];
    auditChart=new Chart(plot.querySelector('canvas'),{
      type:'bar',
      data:{labels:['registered','cancelled'],datasets:[{data:totals,backgroundColor:['#77a74b','#c78845'],borderRadius:4,barThickness:14}]},
      options:{indexAxis:'y',maintainAspectRatio:false,events:[],
        animation:reducedMotion.matches?false:{duration:280},
        plugins:{legend:{display:false},tooltip:{enabled:false}},
        scales:{x:{min:0,max:Math.max(1,totals[0]),display:false},y:{display:false,offset:true}}}
    });
  }catch{
    chartLibrary=null;
    const plot=current() && report.querySelector('.audit-plot');
    if(plot)plot.hidden=true;
  }
}

function auditSummary(summary){
  let changes;
  try{changes=JSON.parse(summary);}catch{}
  if(!changes || !Object.hasOwn(changes,'before') || !Object.hasOwn(changes,'after')){
    return `<p class="audit-summary">${text(summary||'—')}</p>`;
  }
  const extra=Object.fromEntries(Object.entries(changes).filter(([key,value])=>
    !['before','after'].includes(key) && value!=null && value!==''));
  return `<dl class="audit-change">${[['before','变更前'],['after','变更后']].map(([key,title])=>
    `<div><dt>${title}</dt><dd><pre>${text(JSON.stringify(changes[key],null,2))}</pre></dd></div>`).join('')}</dl>
    ${Object.keys(extra).length?`<h3>附加说明</h3><pre class="audit-summary">${text(JSON.stringify(extra,null,2))}</pre>`:''}`;
}

function auditLogReport(rows){
  const filters=[['actor_id','操作人 ID'],['type','对象类型'],['id','对象 ID'],['start','起始时间'],['end','结束时间']];
  return `<h2 id="audit-report-title" tabindex="-1">操作审计</h2>
    ${filters.some(([key])=>auditFilters[key])?`<div class="audit-filter-summary">
      <dl>${filters.filter(([key])=>auditFilters[key]).map(([key,title])=>`<div><dt>${title}</dt><dd>
        ${key==='start'||key==='end'?date(auditFilters[key]):`<span data-i18n-key="${text(auditFilters[key])}">${text(auditFilters[key])}</span>`}
      </dd></div>`).join('')}</dl>${button('audit_clear','','清除筛选','subtle')}</div>`:''}
    ${rows.length?`<table class="audit-log" aria-labelledby="audit-report-title"><tbody>${rows.map(r=>`<tr><td>
      <details class="audit-event"><summary><span class="audit-action">
        <strong data-i18n-key="${text(r.action)}">${text(r.action)}</strong>
        <span><span data-i18n-key="${text(r.object_type)}">${text(r.object_type)}</span>${r.object_id==null?'':` #${r.object_id}`}</span>
      </span><span class="audit-event-meta">${date(r.created)} ${badge(({success:'成功',failure:'失败'})[r.result]||r.result)}</span></summary>
        <dl class="audit-event-fields"><div><dt>操作人</dt><dd>${r.actor_id==null?'—':`#${r.actor_id}`} · <span>${text(label(r.role))}</span></dd></div>
        <div><dt>请求编号</dt><dd><code>${text(r.request_id)}</code></dd></div></dl>
        ${auditSummary(r.summary)}
      </details></td></tr>`).join('')}</tbody></table>`:empty('没有符合条件的审计记录')}
    <div class="actions audit-paging">
      ${auditOffset?button('audit_previous','','上一页'):''}
      ${rows.length?`<span>${auditOffset+1}–${auditOffset+rows.length}</span>`:''}
      ${rows.length===100?button('audit_next','','下一页'):''}
    </div>`;
}

async function loadAuditReport(moveFocus=false){
  const report=document.querySelector('#report'), status=document.querySelector('#audit-status');
  if(!report || page!=='audit')return;
  const request=++auditRequest, mode=auditMode;
  const current=()=>report.isConnected && request===auditRequest;
  auditChart?.destroy();
  auditChart=null;
  report.replaceChildren();
  report.setAttribute('aria-busy','true');
  status.textContent='正在加载…';
  for(const tab of document.querySelectorAll('.audit-workspace [aria-pressed]')){
    tab.setAttribute('aria-pressed',String(tab.dataset.action===mode));
  }
  try{
    if(mode==='audit_log'){
      const rows=await api('audit?'+new URLSearchParams({...auditFilters,offset:auditOffset}));
      if(!current())return;
      report.innerHTML=auditLogReport(rows);
    }else{
      const [from,to]=statisticsRange(mode);
      const stats=await api('statistics?'+new URLSearchParams({start:from,end:to}));
      if(!current())return;
      report.innerHTML=statisticsReport(stats,from,to);
      mountAuditChart(report,stats,current);
    }
    status.textContent='';
    if(moveFocus)report.querySelector('#audit-report-title')?.focus({preventScroll:true});
  }catch(error){
    if(!current())return;
    status.textContent=error.message;
    report.innerHTML=button('audit_retry','','重试');
    if(moveFocus)report.querySelector('button')?.focus({preventScroll:true});
  }finally{
    if(current())report.setAttribute('aria-busy','false');
  }
}

function showActivity(id){
  const a=state.activities.find(a=>a.id===id);
  const registration=state.registrations.find(r=>r.activity_id===id&&r.user_id===state.user.id&&r.status!=='cancelled');
  dialog(a.title,`${badge(a.status)}${state.user.active && ['published','running'].includes(a.status)?`<div class="activity-guide-entry">${button('activity_guide',id,'第一次参加？看准备指南')}</div>`:''}<dl class="detail-list"><dt>活动说明</dt><dd>${userText(a.description)}</dd><dt>路线</dt><dd>${userText(a.route)}</dd><dt>集合地点</dt><dd>${userText(a.place)}</dd><dt>时间（北京时间）</dt><dd>${date(a.start)} → ${date(a.end)}</dd><dt>报名截止</dt><dd>${date(a.deadline)}</dd><dt>难度 / 名额 / 负责人</dt><dd><span>${text(a.difficulty)}</span> · ${a.enrolled}/${a.capacity} · ${userText(a.owner_name)}</dd><dt>安全须知</dt><dd>${userText(a.safety)}</dd></dl><p class="notice warning">距活动开始至少 24 小时可直接取消。开始前不足 24 小时可提交例外取消申请，由管理员裁定。报名成功后仍须单独预约装备。</p>${registration?'<p>你已报名，前往“我的行程”预约关联装备。</p>':''}`,a.status==='published'&&!registration?()=>command('register',{id}):null,'确认报名');
}
function editActivity(id,copy=false){
  const a=state.activities.find(a=>a.id===id)||{};
  const start=a.start||new Date(Date.now()+3*86400000).toISOString();
  const end=a.end||new Date(Date.now()+3*86400000+5*3600000).toISOString();
  dialog(copy?'复制为新活动草稿':id?'编辑活动草稿':'创建活动草稿',field('title','活动标题','text',a.title)+area('description','活动说明',a.description)+area('route','路线',a.route)+field('place','集合地点','text',a.place)+`<div class="form-grid">${field('start','开始时间 · 北京时间','datetime-local',local(start))}${field('end','结束时间 · 北京时间','datetime-local',local(end))}${field('deadline','报名截止 · 北京时间','datetime-local',local(a.deadline||start),false)}${field('capacity','人数上限','number',a.capacity||12)}</div>`+select('difficulty','难度',[['入门','入门'],['轻松','轻松'],['进阶','进阶']],a.difficulty)+select('sport_type','运动类型（选填）',[['','未指定'],...sportOptions],a.sport_type)+area('safety','安全提示',a.safety),async data=>{
    const saved = await command('save_activity',{...data,id:copy?undefined:id,capacity:Number(data.capacity),start:zoned(data.start),end:zoned(data.end),deadline:data.deadline?zoned(data.deadline):undefined});
    if (page==='leader') Object.assign(workspaces.leader,{section:'activities',selected:'activity-'+saved.id,detail:true});
  },'保存草稿');
}
function editEquipment(id){
  const e=state.equipment.find(e=>e.id===id)||{};
  const revision=state.equipment_revisions.find(x=>x.equipment_id===id && ['draft','pending'].includes(x.status));
  const detail=revision?JSON.parse(revision.details):e;
  dialog(id?'编辑装备资料':'登记装备',field('asset','唯一资产编号','text',detail.asset)+field('name','装备名称','text',detail.name)+field('type','装备类型','text',detail.type)+area('description','描述',detail.description)+field('place','交接地点','text',detail.place)+field('available_from','可服务开始 · 北京时间','datetime-local',local(detail.available_from||new Date()))+field('available_to','可服务结束 · 北京时间','datetime-local',local(detail.available_to||new Date(Date.now()+365*86400000)))+
    field('opens','每日开放时间 · 北京时间','time',detail.opens||'',false)+field('closes','每日关闭时间 · 北京时间','time',detail.closes||'',false),
    data=>command('save_equipment',{...data,id,available_from:zoned(data.available_from),available_to:zoned(data.available_to)}));
}
function reserve(equipmentId,registrationId){
  const r=state.registrations.find(r=>r.id===registrationId);
  const a=r?state.activities.find(a=>a.id===r.activity_id):null;
  const equipment=state.equipment.filter(e=>e.status==='active' && !e.locked);
  function chooseTime(ids){
    const start=a?.start||new Date(Date.now()+3600000).toISOString(),end=a?new Date(Math.ceil(new Date(a.end).getTime()/60000)*60000).toISOString():new Date(Date.now()+5*3600000).toISOString();
    const selected = ids.map(id=>equipment.find(item=>item.id===id));
    const details = selected.map(item=>{
      const photo = equipmentPhoto(item);
      return `<div class="booking-gear">${photo?`<img src="${photo[0]}" alt="装备参考图">`:''}<div><h3>${userText(item.name)}</h3><span class="muted">${userText(item.asset)} · ${userText(item.type)}</span></div></div>`;
    }).join('');
    const handovers = selected.map(item=>`<section class="booking-location"><h3>${userText(item.name)}</h3><p>${userText(item.place)}</p><p class="muted"><span>负责人：</span> ${userText(item.owner_name)}</p>${item.description?`<details class="booking-description"><summary>装备介绍与使用提醒</summary><p>${userText(item.description)}</p></details>`:''}</section>`).join('');
    dialog(a?'为活动预约装备':'预约共享装备',`<div class="booking-columns"><div class="booking-main"><div class="booking-intro"><span class="booking-kicker">准备好，下一次出发。</span><p>选好时间，再到交接点领取装备。</p></div>${details}${a?`<p><span>关联活动：</span>${userText(a.title)}</p>`:''}<section class="booking-time"><div class="booking-section-heading"><h3>安排取还时间</h3><span>北京时间 UTC+8</span></div><div class="booking-fields">${field('start','取用时间','datetime-local',local(start))}${field('end','应还时间','datetime-local',local(end))}</div><div class="booking-availability"><button type="button" class="booking-check">检查时段冲突</button><p class="booking-feedback" role="status">选择时间后可检查装备是否可用。</p></div></section></div><section class="booking-side" aria-label="交接与预约须知"><span class="booking-kicker">交接与预约须知</span>${handovers}<div class="booking-rule"><strong>无需支付或押金</strong><p>到现场由负责人核验预约并交接装备。</p></div><div class="booking-rule"><strong>按时取用与归还</strong><p>取用截止、应还时间及后续状态以预约记录为准。逾期未还的装备暂停新增预约。</p></div><div class="booking-rule"><strong>多件装备一起确认</strong><p>任一件冲突，整单不提交，不会产生部分占用。不同预约可首尾衔接。</p></div></section></div>`,data=>{
      let selectedStart=zoned(data.start), selectedEnd=zoned(data.end);
      if(a && data.start===local(a.start)) selectedStart=a.start;
      if(a && data.end===local(end)) selectedEnd=a.end;
      return command('reserve',{start:selectedStart,end:selectedEnd,registration_id:registrationId,equipment_ids:ids});
    },'确认预约');
    modal.classList.add('booking-dialog');
    const form = modal.querySelector('#modal-form');
    const notice = modal.querySelector('.booking-feedback');
    const check = modal.querySelector('.booking-check');
    const setNotice = message=>{
      notice.dataset.i18nKey=message;
      notice.textContent=I18n.t(message);
    };
    let checkVersion = 0;
    form.querySelectorAll('input').forEach(input=>input.addEventListener('input',()=>{
      checkVersion++;
      setNotice('时间已更新，请重新检查可用性。');
    }));
    check.onclick=async()=>{
      if (!form.reportValidity()) return;
      const selectedStart=zoned(form.elements.start.value),selectedEnd=zoned(form.elements.end.value);
      if (new Date(selectedEnd)<=new Date(selectedStart)) {
        setNotice('归还时间需要晚于取用时间。');
        return;
      }
      const version = ++checkVersion;
      check.disabled=true;
      setNotice('正在检查所选时段…');
      try{
        const available=await api('availability?'+new URLSearchParams({start:selectedStart,end:selectedEnd}));
        if (version!==checkVersion) return;
        setNotice(ids.every(id=>available.some(e=>e.id===id))?'所选器械当前可预约；提交时仍会重新校验。':'所选器械有冲突或不在服务时段，请调整时间或更换器械。');
      }catch(error){if (version===checkVersion) {delete notice.dataset.i18nKey;notice.textContent=error.message;}}finally{check.disabled=false;}
    };
  }
  if(equipmentId && equipment.some(e=>e.id===equipmentId))return chooseTime([equipmentId]);
  dialog('先选择器械',`<label>健身器材<select name="equipment_choice">${equipment.map(item=>`<option value="${item.id}" data-content-key="${text(item.name)}" data-content-suffix="${text(' · '+item.asset)}">${text(item.name+' · '+item.asset)}</option>`).join('')}</select></label><details><summary>其他器械（可选）</summary>${equipment.map(e=>`<label class="check-row"><input type="checkbox" name="extra_equipment" value="${e.id}"><span>${userText(e.name)}</span></label>`).join('')}</details><p class="small muted">选择器械后，再选择取还时间。</p>`,async data=>{const ids=[...new Set([Number(data.equipment_choice),...Array.from(document.querySelectorAll('[name=extra_equipment]:checked'),el=>Number(el.value))])];return {afterRefresh:()=>chooseTime(ids)};},'下一步：选择时间');
}

function roster(id){
  const a=state.activities.find(a=>a.id===id),rows=state.registrations.filter(r=>r.activity_id===id);
  const reservations=state.reservations.filter(r=>rows.some(reg=>reg.id===r.registration_id));
  dialog('参与名单 · '+a.title,`<a href="/api/roster?id=${id}&lang=${I18n.language}" download="roster-${id}.csv">导出脱敏名单 CSV ↗</a>${rows.map(r=>`<div class="row"><div><strong>${userText(r.user_name)} ${badge(r.status)}</strong><span class="meta">报名 #${r.id}</span></div><div class="actions">${button('view_contact',r.id,'业务联系')}${r.status==='registered'?button('checkin',r.id,'登记签到'):''}${r.status==='checked_in'?button('checkin',r.id,'更正签到')+button('complete_registration',r.id,'确认完成'):''}${r.status==='registered'&&a.status==='ended'?button('report_absence',r.id,'提交缺席证据'):''}</div></div>`).join('')||empty('暂无报名')}<h3>关联装备准备情况</h3>${reservations.map(r=>`<p class="small">${r.user_name?userText(r.user_name):'报名 #'+r.registration_id} · ${userText(r.equipment_name)} · ${label(r.status)} ${text(r.risk||'')}</p>`).join('')||'<p class="muted">暂无关联装备预约</p>'}`,null);
}
async function handle(action,id){
  if(action==='activity_guide') return openActivityGuide(id);
  if(action==='retry_guide') return loadGuide(undefined,true);
  if(action==='return_from_guide'){
    const origin = guideOrigin;
    const activity = await api('activity?id='+id);
    const index = state.activities.findIndex(item=>item.id===id);
    if (index===-1) state.activities.push(activity);
    else state.activities[index] = activity;
    guideOrigin = null;
    guideSelection = {};
    guideData = undefined;
    page = pendingPage = origin.page;
    render();
    window.scrollTo({top:origin.scroll,behavior:'instant'});
    return showActivity(id);
  }
  if(action==='equipment_guide'){
    const item = state.equipment.find(e=>e.id===id);
    if (!item) return;
    if (!modal.open) dialog(item.name,'',null);
    const host = document.querySelector('#modal-body');
    const pending = document.createElement('p');
    pending.dataset.equipmentUsage = id;
    pending.setAttribute('role','status');
    pending.textContent = I18n.t('正在加载指南…');
    host.replaceChildren(pending);
    try {
      const usage = await api('guide?'+new URLSearchParams({equipment:item.type,lang:I18n.language}));
      if (!modal.open || !pending.isConnected) return;
      pending.outerHTML = `<section class="equipment-usage" data-equipment-usage>
        <h3>${userText(usage.title)}</h3>
        <h4>使用前检查</h4><p>${userText(usage.preparation)}</p>
        <h4>怎么用</h4><ol>${usage.steps.map(step=>`<li>${userText(step)}</li>`).join('')}</ol>
        <h4>使用注意事项</h4><p>${userText(usage.caution)}</p>
        <div class="actions">${button('reserve',id,'选择时段 →','primary')}</div>
      </section>`;
      host.firstElementChild.dataset.equipmentUsage = id;
    } catch (error) { if(pending.isConnected) pending.textContent = error.message; }
    return;
  }
  if(action==='read_notification'){
    const userId = state.user.id;
    await command(action,{id});
    if (state?.user.id!==userId) return;
    const item = state.notifications.find(message=>message.id===id);
    if (item && !item.read) {
      item.read=1;
      const total=item.important?'important_unread':'other_unread';
      state[total]=Math.max(0,state[total]-1);
    }
    document.querySelector('.notification-count').textContent=String(notificationBadgeCount());
    if(page!=='messages' || messageSection!=='inbox')return;
    const reading = selectedMessage===id;
    if(unreadOnly && reading) selectedMessage=null;
    const focus = unreadOnly ? '[data-unread=unread]' : `[data-message-id="${id}"]`;
    redrawMessages(reading?focus:undefined);
    return;
  }
  if(action==='read_other_notifications'){
    const userId=state.user.id;
    const {through_id}=await command(action,{});
    if(state?.user.id!==userId)return;
    state.otherReadThrough=Math.max(state.otherReadThrough||0,through_id);
    for(const item of state.notifications){
      if(!item.important && item.id<=through_id)item.read=1;
    }
    state.other_unread=state.notifications.filter(item=>!item.important && !item.read).length;
    document.querySelector('.notification-count').textContent=String(notificationBadgeCount());
    if(page==='messages' && messageSection==='inbox'){
      if(unreadOnly && state.notifications.find(item=>item.id===selectedMessage)?.read)selectedMessage=null;
      redrawMessages(unreadOnly?'[data-unread=unread]':'[data-unread=all]');
      toast('其他消息已标记为已读');
    }
    return;
  }
  if(action==='message_credit'){
    const ownViolation=state.violations.find(v=>v.id===id && v.user_id===state.user.id);
    linkedViolationId=ownViolation?.id ?? null;
    messageSection='credit';
    selectedMessage=null;
    const selector=ownViolation?`#credit-record-${id}`:'#credit-title';
    redrawMessages(selector);
    return;
  }
  if(action==='logout'){
    await api('logout',{});
    state=null;page='activities';filter='全部';search='';gearType='';
    guideSelection={};guideOrigin=null;guideData=undefined;
    expandedRecords.clear();recordsSection='my-registrations';selectedTripId=undefined;
    equipmentLoans=undefined;selectedLoanId=undefined;equipmentHistoryOpen=false;
    messageSection='inbox';unreadOnly=false;selectedMessage=null;messageSettingsOpen=false;linkedViolationId=null;
    Object.assign(workspaces.leader,{section:'handover',selected:null,detail:false});
    Object.assign(workspaces.admin,{section:'reviews',selected:null,detail:false});
    handoverFilter='all';
    auditChart?.destroy();auditChart=null;auditRequest++;
    auditMode='weekly';auditFilters={};auditOffset=0;
    history.replaceState(null,'','/');
    renderAuth();return;
  }
  if(action==='loan_detail') {showLoanDetail(id);return;}
  if(action==='activity'){
    if(!state.activities.some(a=>a.id===id))state.activities.push(await api('activity?id='+id));
    return showActivity(id);
  }
  if(action==='new_activity'||action==='edit_activity'||action==='copy_activity')return editActivity(id,action==='copy_activity');
  if(action==='new_equipment'||action==='edit_equipment')return editEquipment(id);
  if(action==='reserve'){
    if (modal.querySelector('[data-equipment-usage]')) modal.close();
    return reserve(id);
  }
  if(action==='linked_reserve'){
    const registration=state.registrations.find(r=>r.id===id);
    if(!state.activities.some(a=>a.id===registration.activity_id))state.activities.push(await api('activity?id='+registration.activity_id));
    return reserve(undefined,id);
  }
  if(action==='roster')return roster(id);
  if(['view_contact','reservation_contact'].includes(action))return dialog('查看业务联系方式',area('reason','业务联系理由'),async data=>{const result=await api('contact',{...(action==='reservation_contact'?{reservation_id:id}:{id}),...data});return {afterRefresh:()=>dialog('业务联系方式',`<p data-user-content>${text(result.account)}</p>`,null)};});
  if(action==='checkin'){
    const r=state.registrations.find(r=>r.id===id);
    return dialog('签到记录',select('status','签到状态',[['checked_in','已签到'],['registered','撤销签到']],r.status==='checked_in'?'checked_in':'checked_in')+field('checkin','签到时间 · 北京时间','datetime-local',local(r.checkin||new Date()),false)+area('reason','操作说明 / 理由'),data=>command('checkin',{id,...data,checkin:data.checkin?zoned(data.checkin):undefined}));
  }

  if(modal.open)modal.close();
  if(['review_activity','review_equipment','review_equipment_revision','review_violation','review_appeal','review_cancellation','review_capacity','accept_replacement'].includes(action)){
    const revision=state.equipment_revisions.find(x=>action==='review_equipment_revision'&&x.id===id);
    const detail=revision?JSON.parse(revision.details):null;
    const cancellation=action==='review_cancellation'?state.cancellation_requests.find(x=>x.id===id):null;
    const appeal=action==='review_appeal'?state.appeals.find(x=>x.id===id):null;
    const replacement=action==='accept_replacement'
      ? state.replacements.find(x=>x.id===id) || equipmentLoans?.active?.groups.flatMap(group=>group.items)
        .find(item=>item.replacement?.id===id)?.replacement
      : null;
    const proposed=replacement?state.equipment.find(x=>x.id===replacement.equipment_id):null;
    const information=(detail?`<p>${userText(detail.name)} · ${userText(detail.asset)}<br>${userText(detail.description)}<br>${userText(detail.place)}<br>${date(detail.available_from)} → ${date(detail.available_to)}<br>${text(detail.opens||'')} ${text(detail.closes||'')}</p>`:'')+
      (cancellation?`<p>${userText(cancellation.reason)}</p>${evidenceLinks(cancellation)}`:'')+
      (replacement?`<p>替代装备 #${replacement.equipment_id} ${userText(proposed?.name||'')} · ${userText(proposed?.place||'')}</p>`:'')+
      (appeal?evidenceLinks(appeal):'');
    return dialog('审核与处理',information+select('decision','处理结果',[['yes','批准 / 支持 / 生效'],['no','驳回 / 撤销']])+
      (replacement?'':area('reason','处理理由'))+(action==='review_appeal'?field('password','重新验证管理员密码','password'):''),
      data=>command(revision?'review_equipment':action,{...data,id:revision?revision.equipment_id:id,revision_id:revision?.id,
        review_token:action==='review_equipment'?state.equipment.find(x=>x.id===id)?.review_token:undefined,approve:data.decision==='yes'}));
  }
  if(['cancel_activity','cancel_registration','request_cancellation','appeal','report_damage'].includes(action)) {
    const titles={cancel_activity:'取消 / 中止活动',cancel_registration:'取消报名',request_cancellation:'申请例外取消',appeal:'提交申诉',report_damage:'报告损坏'};
    return dialog(titles[action],area('reason','操作说明 / 理由')+(['request_cancellation','appeal','report_damage'].includes(action)?imageField:''),data=>command(action,{id,...data}));
  }
  if(action==='violation_detail') {
    const {violation:v,appeal_deadline:deadline,restrictions}=await command(action,{id});
    const record=state.violations.find(item=>item.id===id && item.user_id===state.user.id);
    if(record)record.read_at=v.read_at;
    document.querySelector(`#credit-record-${id} .credit-note`)?.remove();
    const pending=state.appeals.find(item=>item.violation_id===id && item.status==='pending');
    return dialog('违规详情',`<p>${label(v.kind)} ${badge(v.status)}</p><p>${userText(v.evidence)}</p><p><span>发生于</span> ${date(v.event_time)}</p>
      ${restrictions.map(r=>`<p><span>限制期间</span> ${date(r.start)} — ${date(r.end)}${r.revoked?' · <span>已撤销</span>':''}</p>`).join('')}
      ${deadline?`<p><span>申诉截止</span> ${date(deadline)}</p>`:''}
      ${pending?button('appeal_evidence',pending.id,'补充证据'):v.status==='effective' && deadline && new Date(deadline)>=new Date()?button('appeal',id,'提交申诉'):''}`,null);
  }
  if(action.endsWith('_evidence')){
    const type={appeal_evidence:'appeals',cancellation_evidence:'cancellation_requests',reservation_evidence:'reservations'}[action];
    if(type) return dialog('补充证据',field('reason','补充说明','text','',false)+imageField,data=>command('add_evidence',{id,type,...data}));
  }
  if(action==='report_absence')return dialog('提交缺席证据',area('evidence','证据说明（由管理员核定后生效）'),data=>command(action,{id,...data}));
  if(action==='borrow')return dialog('线下交接 · 确认借出',area('note','借用人、实物核验与出借状态'),data=>command(action,{id,...data}));
  if(action==='return')return dialog('归还验收',select('condition','实物完好情况',[['good','完好'],['damaged','损坏（转维修并提交核定）']])+field('received','实际交回时间 · 北京时间（留空沿用已登记时间或当前时间）','datetime-local','',false)+area('note','验收说明 / 损坏证据')+imageField,data=>command(action,{id,...data,received:data.received?zoned(data.received):undefined}));
  if(action==='receive_return'){
    const r=state.reservations.find(x=>x.id===id);
    return dialog('登记实物交回',field('received','实际交回时间 · 北京时间','datetime-local',r.received?local(r.received):'',false)+
      (r.received?area('reason','更正原因')+area('evidence','更正证据'):field('reason','补录说明','text','',false)),
      data=>command(action,{id,...data,received:data.received?zoned(data.received):undefined}));
  }
  if(action==='flag_equipment_terms'){
    const r=state.reservations.find(x=>x.id===id);
    return dialog('标记交接异常',area('reason','说明无法兑现的交接条件'),data=>command(action,{id:r.equipment_id,reservation_id:id,...data}));
  }
  if(action==='equipment_state')return dialog('更新装备状态',select('status','装备状态',[['active','在役'],['maintenance','维修'],['retired','停用']])+area('reason','状态说明'),data=>command(action,{id,...data}));
  if(action==='manage_user'){
    const u=state.users.find(u=>u.id===id);
    return dialog('管理用户 · '+u.name,select('role','角色',[['user','普通用户'],['leader','活动领队']],u.role)+select('active','账号状态',[[1,'启用'],[0,'停用']],u.active)+field('password','重新验证管理员密码','password'),data=>command(action,{id,...data,active:Number(data.active)}));
  }
  if(action==='transfer') {
    const leads=state.users.filter(u=>u.role==='leader'&&u.active).map(u=>[u.id,u.name]);
    return dialog('责任移交',select('source_id','移交领队',leads)+select('owner_id','接收领队',leads)+area('reason','移交原因')+field('password','重新验证管理员密码','password'),data=>command(action,{...data,source_id:Number(data.source_id),owner_id:Number(data.owner_id)}));
  }
  if(action==='confirm_transfer'||action==='approve_transfer'){
    const info=state.transfers.find(x=>x.id===id);
    const items=JSON.parse(info.manifest);
    const manifest=`<p>${userText(info.reason)}</p><p>活动 ${text(items.activities.join(', '))}</p><p>装备 ${text(items.equipment.join(', '))}</p><p>未完结借还 ${text(items.reservations.join(', '))}</p>`;
    return dialog('责任移交清单',manifest+(action==='approve_transfer'?field('password','重新验证管理员密码','password'):''),data=>command(action,{id,...data,manifest:info.manifest}));
  }
  if(action==='change_capacity')return dialog('调整名额',field('capacity','新人数上限','number',state.activities.find(a=>a.id===id)?.capacity),data=>command(action,{id,capacity:Number(data.capacity)}));
  if(action==='set_independent_limit')return dialog('独立预约借期',field('hours','最长借用小时数','number',state.independent_limit),data=>command(action,{hours:Number(data.hours)}));
  if(action==='equipment_locks')return dialog('临时锁定装备',state.equipment.filter(e=>!['draft','pending'].includes(e.status)).map(e=>taskRow(e.name,'lock_equipment',e.id,e.locked?'解除锁定':'临时锁定')).join(''),null);
  if(action==='lock_equipment')return dialog('更新装备锁定',area('reason','变更原因'),data=>command(action,{id,...data,locked:!state.equipment.find(e=>e.id===id)?.locked}));
  if(action==='propose_replacement')return dialog('提议换装',select('equipment_id','替代装备',state.equipment.filter(e=>e.status==='active'&&!e.locked).map(e=>[e.id,e.name+' · '+e.asset])),data=>command(action,{id,equipment_id:Number(data.equipment_id)}));
  if(action==='view_cancellation'){
    const item=state.cancellation_requests.find(x=>x.id===id);
    return dialog('例外取消申请',`<p>${userText(item.reason)}</p>${evidenceLinks(item)}`,null);
  }
  if(action==='due_soon')return dialog('未来 24 小时待归还',state.due_soon.map(r=>`<p>${userText(r.name)} · #${r.id} · ${date(r.end)}</p>`).join(''),null);
  if(action==='reminder_preference'){await command(action,{enabled:!state.reminder_preference});await refresh();return;}
  if(action==='operation_lookup')return dialog('查询操作结果',field('id','请求编号','text',latestOperation),async data=>{
    const result=await api('operation?id='+encodeURIComponent(data.id));
    const message=result.error?.[1]||result.message||'操作已处理';
    return {afterRefresh:()=>dialog('操作结果',`<p>${text(message)}</p>`,null)};
  });
  if(action==='create_admin')return dialog('创建管理员',field('name','管理员姓名')+field('account','管理员邮箱','email')+
    field('new_password','初始密码','password')+field('password','重新验证管理员密码','password'),data=>command(action,data));
  if(action==='course_review')return dialog('证据保留与清理',
    button('record_course_review','','记录课程复查结束时间')+(state.course_review_closed?button('cleanup_evidence','','清理到期附件'):''),null);
  if(action==='record_course_review')return dialog('记录课程复查结束时间',field('closed','结束时间 · 北京时间','datetime-local')+
    field('password','重新验证管理员密码','password'),data=>command(action,{...data,closed:zoned(data.closed)}));
  if(action==='cleanup_evidence')return dialog('清理到期附件',field('password','重新验证管理员密码','password'),
    async data=>{const result=await command(action,data);return {afterRefresh:()=>dialog('清理结果',`<p>已清理 ${result.removed.length} 张到期图片</p>`,null)};});
  if(action==='classify_violation')return dialog('违规分类',select('severity','严重程度',[['minor','轻微'],['major','严重']])+area('reason','分类理由'),data=>command(action,{id,...data}));
  if(action==='contact_settings')return dialog('验证备用联系方式',field('account','邮箱 / 手机号')+field('password','重新验证账号密码','password'),async data=>{
    const result=await api('contact-code',data);
    return {afterRefresh:()=>dialog('验证联系方式',(result.demo_code?`<p class="notice">教学验证码：${text(result.demo_code)}</p>`:'')+field('code','6 位验证码')+
      select('primary','联系方式用途',[['no','作为备用联系方式'],['yes','更换主联系方式']]),form=>api('update-contact',{...data,...form,primary:form.primary==='yes',challenge:result.challenge}))};
  });
  if(['weekly','monthly','audit_log'].includes(action)){
    if(action!==auditMode){auditMode=action;await loadAuditReport();}
    return;
  }
  if(action==='audit_retry')return loadAuditReport(true);
  if(action==='audit_previous'||action==='audit_next'){
    auditOffset=Math.max(0,auditOffset+(action==='audit_next'?100:-100));return loadAuditReport(true);
  }
  if(action==='audit_clear'){auditFilters={};auditOffset=0;return loadAuditReport(true);}
  if(action==='audit_query'){
    const {actor_id,type,id,start,end}=auditFilters;
    return dialog('查询审计',field('actor_id','操作人 ID（可选）','number',actor_id,false)
      +select('type','对象类型',[['','全部'],['activities','活动'],['equipment','装备'],['reservations','预约'],['registrations','报名'],['review_violation','违规核定'],['review_appeal','申诉裁定']],type)
      +field('id','对象 ID（可选）','number',id,false)
      +field('start','起始时间（可选，北京时间）','datetime-local',start?local(start):'',false)
      +field('end','结束时间（可选，北京时间）','datetime-local',end?local(end):'',false),data=>{
      auditFilters={...data,start:zoned(data.start),end:zoned(data.end)};
      auditOffset=0;auditMode='audit_log';
      return {afterClose:()=>loadAuditReport(true)};
    },'查询操作审计');
  }
  await command(action,{id});await refresh();toast('操作成功');
}
function revealSection(id, behavior){
  const section = document.getElementById(id);
  if (!section) return;
  if (id !== 'app-main') history.replaceState(null,'','#'+id);
  (section.querySelector('h2[tabindex]') || section).focus({preventScroll:true});
  section.scrollIntoView({behavior,block:'start'});
}

function enterView(element){
  if (element && !reducedMotion.matches) {
    element.animate([{opacity:.65,transform:'translateY(4px)'},{opacity:1,transform:'translateY(0)'}],
      {duration:160,easing:'ease-out'});
  }
}

function setDisclosure(control, open){
  control.setAttribute('aria-expanded',String(open));
  document.getElementById(control.getAttribute('aria-controls')).inert = !open;
}

function redrawMessages(selector, animate=false){
  const content = document.querySelector('#content');
  const scroll = scrollY;
  content.innerHTML = messagesView();
  mountPagination();
  const focus = selector && (content.querySelector(selector) || content.querySelector('#messages-title'));
  window.scrollTo({top:scroll,behavior:'instant'});
  if(!focus)return;
  focus.focus({preventScroll:true});
  focus.scrollIntoView({block:'nearest',behavior:'instant'});
  if(animate){
    const detail=content.querySelector('.inbox-entry.is-open .inbox-detail');
    detail?.querySelector('.inbox-body').scrollIntoView({block:'nearest',behavior:'instant'});
    enterView(detail);
  }
}

document.addEventListener('click',async event=>{
  const sectionLink = event.target.closest('a[data-section-link]');
  if (sectionLink && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    const section = sectionLink.dataset.sectionLink;
    if (Object.hasOwn(sections,section) && sections[section]==='records') {
      if (page==='records' && recordsSection===section) {
        revealSection(section,'instant');
        return;
      }
      recordsSection = section;
      if (page !== 'records') {
        pendingPage = 'records';
        await transitionContent(()=>{page='records';render();revealSection(section,'instant');});
      } else {
        disposeTripMap();
        document.querySelector('#content').innerHTML = recordsView();
        setupTripMap();
        mountEquipmentLoans();
        mountPagination();
        history.replaceState(null,'','#'+section);
        document.querySelector(`[data-section-link="${section}"]`).focus({preventScroll:true});
        enterView(document.getElementById(section));
      }
    } else if (section === 'sessions' && page !== 'activities') {
      pendingPage = 'activities';
      await transitionContent(()=>{
        page = 'activities';
        filter = '全部';
        search = '';
        render();
        revealSection(section,'instant');
      });
    } else {
      revealSection(section,reducedMotion.matches?'instant':'smooth');
    }
    return;
  }
  const target=event.target.closest('button') || event.target.closest('.card')?.querySelector('[data-action]');if(!target || target.disabled)return;
  const workspace = Object.hasOwn(workspaces,page) ? workspaces[page] : null;
  if (workspace && target.dataset.workspaceSection) {
    workspace.section = target.dataset.workspaceSection;
    workspace.selected = null;
    workspace.detail = false;
    redrawWorkspace(`[data-workspace-section="${workspace.section}"]`);
    return;
  }
  if (workspace && target.dataset.workspaceItem) {
    workspace.selected = target.dataset.workspaceItem;
    workspace.detail = true;
    redrawWorkspace(narrowWorkspace.matches?'#operations-detail-title':`[data-workspace-item="${workspace.selected}"]`,true);
    if (narrowWorkspace.matches) document.querySelector('#operations-title').scrollIntoView({block:'start'});
    return;
  }
  if (workspace && target.hasAttribute('data-workspace-back')) {
    workspace.detail = false;
    redrawWorkspace(`[data-workspace-item="${workspace.selected}"]`);
    document.activeElement.scrollIntoView({block:'nearest'});
    return;
  }
  if (page==='leader' && target.dataset.handoverFilter) {
    handoverFilter = target.dataset.handoverFilter;
    workspace.selected = null;
    workspace.detail = false;
    redrawWorkspace(`[data-handover-filter="${handoverFilter}"]`);
    return;
  }
  if (target.dataset.loanSelect && equipmentLoans?.active) {
    selectedLoanId = Number(target.dataset.loanSelect);
    const withinFocus = target.closest('.loan-focus');
    renderEquipmentLoans('active');
    const next = withinFocus && document.querySelector(`[data-loan-select="${selectedLoanId}"]`);
    if (next) next.focus({preventScroll:true});
    else {
      const title = document.querySelector('#loan-focus-title');
      title.tabIndex = -1;
      title.focus({preventScroll:true});
      title.scrollIntoView({block:'center',behavior:reducedMotion.matches?'instant':'smooth'});
    }
    return;
  }
  if (target.dataset.loanMore) return loadEquipmentLoans(target.dataset.loanMore,true);
  if (target.dataset.loanRetry) return loadEquipmentLoans(target.dataset.loanRetry);
  if (target.hasAttribute('data-loan-credit')) {
    modal.close();
    await transitionContent(()=>{
      page = pendingPage = 'messages';
      messageSection = 'credit';
      history.replaceState(null,'','/');
      render();
      document.querySelector('#messages-title')?.focus();
    });
    return;
  }
  if(target.hasAttribute('data-language')){
    if(page==='coach') await loadGuide();
    const usage = modal.open ? modal.querySelector('[data-equipment-usage]') : null;
    if (usage) await handle('equipment_guide',Number(usage.dataset.equipmentUsage));
    return;
  }
  if(target.dataset.scroll){const behavior=reducedMotion.matches?'instant':'smooth';if(target.dataset.scroll==='top')window.scrollTo({top:0,behavior});else document.getElementById(target.dataset.scroll)?.scrollIntoView({behavior,block:'start'});return;}
  if(target.dataset.tripId){selectTrip(Number(target.dataset.tripId));return;}
  if(target.dataset.guidePan) return panSportDeck(Number(target.dataset.guidePan));
  if(target.hasAttribute('data-guide-browse') && guideData){
    guideBrowse = true;
    focusedSport = guideData.guide.sport;
    drawGuide(document.querySelector('#guide-content'),guideData,focusedSport,false);
    window.scrollTo({top:0,behavior:'instant'});
    document.querySelector('.sport-card[aria-pressed=true]')?.focus({preventScroll:true});
    return;
  }
  if(target.dataset.guideSport) return loadGuide(target.dataset.guideSport,true);
  if(target.dataset.guideStep!==undefined){
    const step = Number(target.dataset.guideStep);
    guideStep = step===guideStep ? -1 : step;
    document.querySelectorAll('[data-guide-step]').forEach((control,index)=>{
      control.closest('li').classList.toggle('is-reached',index<=guideStep);
      setDisclosure(control,index===guideStep);
    });
    return;
  }
  if(target.dataset.recordExpand){
    const id = target.dataset.recordExpand;
    const open = !expandedRecords.has(id);
    if(open) expandedRecords.add(id);
    else expandedRecords.delete(id);
    setDisclosure(target,open);
    return;
  }
  if(target.dataset.messageSection){
    if(messageSection===target.dataset.messageSection)return;
    messageSection = target.dataset.messageSection;
    selectedMessage = null;
    linkedViolationId = null;
    redrawMessages(`[data-message-section="${messageSection}"]`);
    return;
  }
  if(target.dataset.unread){
    if(unreadOnly===(target.dataset.unread==='unread'))return;
    unreadOnly = target.dataset.unread==='unread';
    selectedMessage = null;
    redrawMessages(`[data-unread="${target.dataset.unread}"]`);
    return;
  }
  if(target.dataset.messageId){
    const id = Number(target.dataset.messageId);
    selectedMessage = selectedMessage===id ? null : id;
    redrawMessages(`[data-message-id="${id}"]`,selectedMessage!==null);
    return;
  }
  if(target.dataset.catalogType){
    gearType = target.dataset.catalogType;
    pendingPage = 'equipment';
    await transitionContent(()=>{
      page = 'equipment';
      history.replaceState(null,'','/');
      render();
      window.scrollTo({top:0,behavior:'instant'});
      document.querySelector('#equipment-title').focus({preventScroll:true});
    });
    return;
  }
  if(target.dataset.auth){
    if(document.querySelector('#auth-form button:disabled'))return;
    authMode=target.dataset.auth;renderAuth();return;
  }
  if(target.dataset.demo){document.querySelector('[name=account]').value=target.dataset.demo+'@example.test';const password=document.querySelector('[name=password]');if(password)password.value='TrailDemo2026!';return;}
  if(target.dataset.page){
    const next = target.dataset.page;
    if(page===next && !(next==='coach' && guideOrigin))return;
    pendingPage=next;
    await transitionContent(()=>{
      page=next;filter='全部';search='';
      if (next==='coach') {guideOrigin=null;guideSelection={};guideData=undefined;guideStep=0;guideBrowse=false;focusedSport='';}
      if (next==='equipment') gearType='';
      history.replaceState(null,'','/'+(next==='records'?'#'+recordsSection:''));
      render();
      window.scrollTo({top:0,behavior:'instant'});
      document.querySelector('.workspace-title h1, #records-title, #guide-title, #equipment-title')?.focus({preventScroll:true});
    });
    return;
  }
  if(target.dataset.filter){if(filter===target.dataset.filter)return;filter=target.dataset.filter;renderActivityResults();return;}
  if(target.dataset.action){target.disabled=true;try{await handle(target.dataset.action,Number(target.dataset.id)||undefined);}catch(error){toast(error.message);}finally{target.disabled=false;}}
});

document.addEventListener('toggle',event=>{
  if(event.target.id==='message-settings') messageSettingsOpen = event.target.open;
  if(event.target.matches('.loan-history') && event.target.isConnected){
    equipmentHistoryOpen = event.target.open;
    if (equipmentHistoryOpen && !equipmentLoans?.history) loadEquipmentLoans('history');
  }
},true);

window.addEventListener('hashchange',()=>{
  const section = location.hash.slice(1);
  if (!state || !Object.hasOwn(sections,section)) return;
  page = pendingPage = sections[section];
  if (page==='records') recordsSection = section;
  render();
  revealSection(section,'instant');
});

let pickerSequence=0;
function setupRecordLists(root){
  root.querySelectorAll('.panel,#modal-body').forEach((panel,index)=>{
    const rows=[...panel.children].filter(el=>el.classList.contains('row'));
    if(rows.length<=20 || panel.querySelector('.record-controls'))return;
    const controls=document.createElement('div');controls.className='record-controls actions';
    const input=document.createElement('input');input.type='search';input.placeholder='筛选记录';input.setAttribute('aria-label','筛选记录');
    const previous=document.createElement('button');previous.type='button';previous.textContent='上一页';
    const next=document.createElement('button');next.type='button';next.textContent='下一页';
    const count=document.createElement('span');count.setAttribute('aria-live','polite');
    let current=0;
    const update=()=>{
      const matches=rows.filter(row=>row.textContent.toLowerCase().includes(input.value.toLowerCase()));
      current=Math.min(current,Math.max(0,Math.ceil(matches.length/20)-1));
      const visible=new Set(matches.slice(current*20,current*20+20));
      rows.forEach(row=>row.hidden=!visible.has(row));
      previous.disabled=current===0;next.disabled=(current+1)*20>=matches.length;
      count.textContent=`${current+1} / ${Math.max(1,Math.ceil(matches.length/20))} · ${matches.length}`;
    };
    input.oninput=()=>{current=0;update();};previous.onclick=()=>{current--;update();};next.onclick=()=>{current++;update();};
    controls.append(input,previous,count,next);panel.prepend(controls);update();
  });
}
function setupCoachPickers(root=document.querySelector('#content')){
  root?.querySelectorAll('select:not(.picker-native)').forEach((native,index)=>{
    const wrapper=document.createElement('div');wrapper.className='coach-picker';
    native.before(wrapper);wrapper.append(native);native.classList.add('picker-native');native.tabIndex=-1;native.setAttribute('aria-hidden','true');
    const trigger=document.createElement('button');trigger.type='button';trigger.className='picker-trigger';
    trigger.setAttribute('aria-haspopup','listbox');trigger.setAttribute('aria-expanded','false');
    const menu=document.createElement('div');menu.className='picker-menu';menu.id=`ios-picker-${++pickerSequence}`;menu.setAttribute('role','listbox');menu.hidden=true;
    trigger.setAttribute('aria-controls',menu.id);
    const title=native.parentElement.parentElement.firstChild.textContent;
    trigger.setAttribute('aria-label',title);
    wrapper.append(trigger,menu);
    function optionCaption(option){
      const caption=document.createElement('span');
      caption.textContent=option?.textContent || '';
      if (option?.hasAttribute('data-content-key')) {
        caption.dataset.contentKey=option.dataset.contentKey;
        caption.dataset.contentSuffix=option.dataset.contentSuffix || '';
      }
      return caption;
    }
    function sync(){
      trigger.replaceChildren();trigger.append(optionCaption(native.selectedOptions[0]));
      const chevron=document.createElement('span');chevron.className='picker-chevron';chevron.textContent='⌄';chevron.setAttribute('aria-hidden','true');trigger.append(chevron);
      menu.replaceChildren();
      [...native.options].forEach(option=>{
        const choice=document.createElement('button');choice.type='button';choice.setAttribute('role','option');choice.setAttribute('aria-selected',String(option.selected));choice.className='picker-option';choice.tabIndex=-1;
        choice.append(optionCaption(option));
        const check=document.createElement('span');check.textContent=option.selected?'✓':'';check.setAttribute('aria-hidden','true');choice.append(check);
        choice.onclick=()=>{native.value=option.value;native.dispatchEvent(new Event('change',{bubbles:true}));close(true);};menu.append(choice);
      });
    }
    function close(focus=false){menu.hidden=true;trigger.setAttribute('aria-expanded','false');if(focus)trigger.focus();}
    trigger.onclick=()=>{
      if(!menu.hidden){close();return;}
      document.querySelectorAll('.picker-menu').forEach(el=>{el.hidden=true;el.previousElementSibling?.setAttribute('aria-expanded','false');});
      menu.hidden=false;trigger.setAttribute('aria-expanded','true');menu.querySelector('[aria-selected=true]')?.focus();
    };
    wrapper.addEventListener('keydown',event=>{
      if(event.key==='Escape'){event.preventDefault();event.stopPropagation();close(true);}
      if(['ArrowDown','ArrowUp','Home','End'].includes(event.key)){
        event.preventDefault();if(menu.hidden){trigger.click();return;}
        const choices=[...menu.children],at=choices.indexOf(document.activeElement);
        const next=event.key==='Home'?0:event.key==='End'?choices.length-1:(at+(event.key==='ArrowDown'?1:-1)+choices.length)%choices.length;
        choices[next].focus();
      }
    });
    wrapper.addEventListener('focusout',event=>{if(!wrapper.contains(event.relatedTarget))close();});
    native.addEventListener('change',sync);if(native.name==='catalog_type')native.addEventListener('change',()=>{gearType=native.value;render();});sync();
  });
}
document.addEventListener('pointerdown',event=>{
  document.querySelectorAll('.coach-picker').forEach(wrapper=>{if(!wrapper.contains(event.target)){wrapper.querySelector('.picker-menu').hidden=true;wrapper.querySelector('.picker-trigger').setAttribute('aria-expanded','false');}});
});
let progressFrame=0;
let homeMotion;
let activityEntrance;
let heroPlayed = false;
let activityCardsPlayed = false;
let topbarHeight = 0;

function setTopbarHeight(topbar){
  const height = Math.ceil(topbar.getBoundingClientRect().height);
  if (height === topbarHeight) return;
  topbarHeight = height;
  document.documentElement.style.setProperty('--topbar-height',`${height}px`);
  if (homeMotion) window.ScrollTrigger?.refresh();
}
const topbarObserver = new ResizeObserver(([entry])=>setTopbarHeight(entry.target));

function resetHomeMotion(){
  activityEntrance?.revert();
  activityEntrance = undefined;
  homeMotion?.revert();
  homeMotion = undefined;
}

function setupHomeMotion(){
  const hero = document.querySelector('.flow-hero');
  const {gsap,ScrollTrigger} = window;
  if (!hero || reducedMotion.matches || !gsap || !ScrollTrigger) return;

  gsap.registerPlugin(ScrollTrigger);
  const scene = hero.querySelector('.hero-scene');
  const muscle = hero.querySelector('.hero-muscle');
  const band = document.querySelector('.motion-band > div');
  const results = document.querySelector('#activity-results');
  const khanCard = document.querySelector('.khan-shortcut');
  homeMotion = gsap.context(()=>{
    if (!heroPlayed && !location.hash && window.scrollY < topbarHeight) {
      gsap.from(muscle,{xPercent:12,y:18,opacity:0,rotate:-23,duration:.85,ease:'power3.out',clearProps:'transform,opacity'});
    }
    heroPlayed = true;

    gsap.timeline({
      defaults:{ease:'none'},
      scrollTrigger:{
        trigger:hero,
        start:()=>`top ${topbarHeight}px`,
        end:()=>`bottom ${topbarHeight}px`,
        scrub:true,
        invalidateOnRefresh:true
      }
    })
      .to(scene,{xPercent:20,yPercent:-18,scale:.78,opacity:.58},0)
      .to(band,{xPercent:-22},0);

    const stacked = window.matchMedia('(max-width:760px)');
    gsap.fromTo(khanCard,{
      x:()=>stacked.matches?-12:-gsap.utils.clamp(24,44,window.innerWidth*.03)
    },{
      x:0,
      ease:'none',
      scrollTrigger:{
        trigger:khanCard,
        start:'clamp(top 92%)',
        end:'clamp(top 42%)',
        scrub:true,
        invalidateOnRefresh:true
      }
    });

    if (!activityCardsPlayed) {
      ScrollTrigger.create({
        trigger:results,
        start:'top 94%',
        once:true,
        onEnter:()=>{
          const cards = results.querySelectorAll('.activity-card');
          if (!cards.length) return;
          activityCardsPlayed = true;
          activityEntrance = gsap.from(cards,{y:14,duration:.48,stagger:{amount:.14},ease:'power3.out',clearProps:'transform'});
        }
      });
    }
  });
}

function updateScrollProgress(){
  const bar=document.querySelector('.scroll-progress');
  if(bar)bar.style.transform=`scaleX(${Math.min(1,scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight))})`;
  progressFrame=0;
}
window.addEventListener('scroll',()=>{if(!progressFrame)progressFrame=requestAnimationFrame(updateScrollProgress);},{passive:true});
reducedMotion.addEventListener('change',()=>{
  resetHomeMotion();
  setupHomeMotion();
  resetGuideMotion();
  setupSportDeck();
});
document.addEventListener('keydown',event=>{
  const current = event.target.closest('[data-guide-sport]');
  if (!current || !['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
  const choices = [...current.parentElement.querySelectorAll('[data-guide-sport]')];
  const index = choices.indexOf(current);
  const next = {ArrowLeft:Math.max(0,index-1),ArrowRight:Math.min(choices.length-1,index+1),
    Home:0,End:choices.length-1}[event.key];
  event.preventDefault();
  choices[next].focus({preventScroll:true});
  const deck = current.closest('.sport-deck');
  if (deck && narrowSportDeck.matches) {
    deck.scrollTo({left:choices[next].offsetLeft-parseFloat(getComputedStyle(deck).paddingLeft),
      behavior:reducedMotion.matches?'instant':'smooth'});
  }
});
refresh();
