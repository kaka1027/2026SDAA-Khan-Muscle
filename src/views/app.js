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
let state, page = 'activities', filter = '全部', search = '', authMode = 'login', modalSubmit;
const labels = {user:'普通用户',leader:'活动领队',admin:'公司管理员',draft:'草稿',pending:'待审核',published:'已发布',running:'进行中',ended:'已结束',cancelled:'已取消',registered:'已报名',checked_in:'已签到',completed:'已完成',active:'在役',maintenance:'维修中',retired:'已停用',reserved:'待取用',borrowed:'借用中',overdue:'逾期未还',effective:'已生效',revoked:'已撤销',supported:'已支持',rejected:'已驳回',absence:'缺席',damage:'损坏',good:'完好',damaged:'损坏',interrupted:'活动中止',pending_inspection:'待验收',closed:'已关闭',approved:'已批准'};
const text = value => String(value ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const label = value => labels[value] || value;
const userText = value => `<span data-user-content>${text(value)}</span>`;
const formatDate = value => new Intl.DateTimeFormat(I18n.language,{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(value));
const date = value => value ? `<time datetime="${text(value)}" data-date>${formatDate(value)}</time>` : '—';
const local = value => {const d = new Date(new Date(value).getTime()+8*3600000);return d.toISOString().slice(0,16);};
const zoned = value => value ? value + ':00+08:00' : '';
const button = (action,id,caption,cls='') => `<button class="${cls}" data-action="${action}" data-id="${id}">${caption}</button>`;
const badge = value => `<span class="badge ${['pending','overdue','maintenance'].includes(value)?'warn':''}">${text(label(value))}</span>`;
const empty = message => `<div class="empty">${message}</div>`;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const sections = {
  sessions:'activities', gear:'activities', 'my-registrations':'records', 'my-equipment':'records'
};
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
  const firstRender = !state;
  try {
    state=await api('state');
    const section = location.hash.slice(1);
    if (firstRender && Object.hasOwn(sections,section)) page = sections[section];
    render();
    if (firstRender && Object.hasOwn(sections,section)) revealSection(section,'instant');
  }
  catch(error) {if(error.status===401){state=null;renderAuth();}else toast(error.message);}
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
  try {const result=await modalSubmit(await formData(event.target));modal.close();await refresh();if(result?.afterRefresh)result.afterRefresh();toast('操作成功');}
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

function renderAuth() {
  resetHomeMotion();
  flowObserver?.disconnect();
  topbarObserver.disconnect();
  app.innerHTML=`<div class="auth"><section class="auth-story">${brand()}<h1>借到好器材，<br>练出你的<br>下一步。</h1><p>共享健身器材 · 预约运动活动 · 一起变强</p><p class="small">户外健身活动与共享装备协同调度平台</p></section><section class="auth-content"><div class="eyebrow">YOUR NEXT REP STARTS HERE</div><h2>${authMode==='signup'?'加入 K’s Muscle':authMode==='reset'?'找回密码':'欢迎回来'}</h2><p class="muted">${authMode==='reset'?'使用已验证的邮箱或手机号重置密码。':'登录后即可报名活动、预约装备，管理你的户外计划。'}</p><div class="auth-tabs"><button data-auth="login">登录</button><button data-auth="signup">注册</button></div><form id="auth-form">${authMode==='signup'?field('name','你的姓名'):''}${field('account','邮箱 / 手机号')}${authMode!=='reset'?field('password','密码（10–128位）','password'):''}<p id="auth-error" class="form-error" role="alert"></p><button class="primary">${authMode==='signup'?'验证并注册':authMode==='reset'?'获取验证码':'登录并探索'}</button></form><button class="subtle" data-auth="reset">忘记密码</button><div class="demo">本机教学账号（须以 --demo 启动）<br>统一密码：TrailDemo2026!<br><button data-demo="user">普通用户</button><button data-demo="leader">活动领队</button><button data-demo="admin">管理员</button></div></section></div>`;
  document.querySelector('#auth-form').onsubmit=async event=>{
    event.preventDefault(); const b=event.target.querySelector('button');b.disabled=true;
    try {
      const data=Object.fromEntries(new FormData(event.target));
      if(authMode==='signup' || authMode==='reset'){
        const mode=authMode;
        const challenge=await api(mode==='signup'?'verify-contact':'reset-request',{account:data.account});
        showVerification(mode,data,challenge);
      } else { await api('login',data); await refresh(); }
    } catch(error){document.querySelector('#auth-error').textContent=error.message;}
    finally{b.disabled=false;}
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
function render() {
  const nav=[['activities','发现活动','活动'],['equipment','健身器材','器材'],['coach','运动助手','助手'],['records','我的行程','行程'],['messages','消息与信用','消息']];
  if(state.user.active && state.user.role==='leader')nav.push(['leader','领队工作台','领队']);
  if(state.user.active && state.user.role==='admin')nav.push(['admin','管理控制台','管理'],['audit','审计与统计','审计']);
  if(!state.user.active) nav.splice(0,3);
  if(!nav.some(item=>item[0]===page))page=state.user.active?'activities':'records';
  resetHomeMotion();
  topbarObserver.disconnect();
  const navItems = nav.map(([id,name,shortName])=>{
    const attrs = `data-page="${id}" class="${page===id?'active':''}" aria-label="${name}" ${page===id?'aria-current="page"':''}`;
    const caption = `<span class="nav-full">${name}</span><span class="nav-short" aria-hidden="true">${shortName}</span>`;
    return id==='activities'
      ? `<a ${attrs} href="/#sessions" data-section-link="sessions">${caption}</a>`
      : `<button ${attrs}>${caption}</button>`;
  }).join('');
  app.innerHTML=`<div class="shell ${page==='activities'?'is-home':''}"><a class="skip-link" href="#app-main" data-section-link="app-main">跳到主要内容</a><aside class="topbar"><a class="home-brand" href="/" aria-label="K's Muscle 首页">${brand()}</a><nav aria-label="主导航">${navItems}</nav><div class="topbar-tools"><button class="message-shortcut" data-page="messages" aria-label="消息与信用">◇<span class="notification-count">${state.reminder_preference?state.notifications.filter(n=>!n.read).length:state.important_unread}</span></button><div class="profile"><span class="avatar">${text(state.user.name[0])}</span><span class="profile-name">${userText(state.user.name)}</span><button data-action="logout" title="退出" aria-label="退出">↗</button></div></div></aside><main class="main" id="app-main" tabindex="-1"><header class="workspace-header"><span class="crumb">K's Muscle &nbsp; / &nbsp; ${nav.find(n=>n[0]===page)?.[2]||''}</span></header><div id="content"></div><footer class="footer"><div>${brand()}<p>K's Muscle · 让每一份力量被共享</p></div><div><span>线下交接 · 线上协同</span><small>时间统一显示为北京时间 UTC+8</small></div><button data-scroll="top" aria-label="回到顶部">↑</button></footer></main><div class="scroll-progress" aria-hidden="true"></div></div>`;
  const topbar = app.querySelector('.topbar');
  setTopbarHeight(topbar);
  topbarObserver.observe(topbar);
  const renderers={activities:activitiesView,equipment:equipmentView,coach:coachView,records:recordsView,messages:messagesView,leader:leaderView,admin:adminView,audit:auditView};
  document.querySelector('#content').innerHTML=(renderers[page]||activitiesView)();
  for(const [collection,paging] of Object.entries(state.pagination||{})){
    if(!paging.has_more)continue;
    const more=document.createElement('button');more.type='button';more.textContent=I18n.t('加载更多')+' · '+I18n.t(label(collection));
    more.onclick=async()=>{
      more.disabled=true;
      try{
        const result=await api('state?'+new URLSearchParams({[collection+'_offset']:state[collection].length}));
        state[collection].push(...result[collection]);state.pagination[collection]=result.pagination[collection];render();
      }catch(error){toast(error.message);more.disabled=false;}
    };
    const host = collection==='activities' && page==='activities' ? '#session-pagination' : '#content';
    document.querySelector(host).append(more);
  }
  setupFlowMotion();
  setupCoachPickers();
  setupRecordLists(document.querySelector('#content'));
  const searchInput=document.querySelector('#search');
  if(searchInput)searchInput.oninput=event=>{search=event.target.value;renderActivityResults();};
}
function heading(english,title,subtitle,extra=''){return `<div class="page-title"><div><div class="eyebrow">${english}</div><h1>${title}</h1><p class="muted">${subtitle}</p></div>${extra}</div>`;}
let coachResult=null;
const coachCharacter = `<svg class="coach-character" viewBox="0 0 300 340" role="img" aria-label="K教练，友好的虚构健身助手"><defs><linearGradient id="coach-shirt" x2="1" y2="1"><stop stop-color="#d9fa55"/><stop offset="1" stop-color="#a7ca37"/></linearGradient></defs><ellipse cx="150" cy="320" rx="83" ry="12" fill="#29361b12"/><g class="coach-body"><path d="M107 247 96 307q14 13 38 2l16-58 16 58q24 11 38-2l-11-60" fill="#303a30"/><path d="M95 303q-18 3-20 15h60v-14m31 0v14h60q-2-12-23-15" fill="#1c251f"/><path d="M105 131c-28-5-46 11-51 34l-7 35c-2 15 13 27 27 18l28-31m93-56c29-6 46 12 51 34l7 35c2 15-13 27-27 18l-28-31" fill="#ddb18b"/><path d="M65 167c-12-10-22-26-22-38l3-30c2-9 15-9 17 1l2 22 19 25" fill="#eac39f"/><path d="M239 167c12-10 22-26 22-38l-3-30c-2-9-15-9-17 1l-2 22-19 25" fill="#eac39f"/><path d="M99 135q21-15 51-15t51 15l14 52-22 12v60q-43 19-86 0v-60l-22-12Z" fill="url(#coach-shirt)"/><path d="M112 162q15 9 30 0m16 0q15 9 30 0m-38 16v61m-28-28q28 9 56 0" stroke="#8eaf3866" stroke-width="3" stroke-linecap="round"/><path d="M128 120v-25h44v25q-22 24-44 0" fill="#dbae89"/><rect x="110" y="43" width="80" height="77" rx="35" fill="#eac39f"/><path d="M109 73q-5-46 41-46t41 46l-12-22q-29 15-59 0Z" fill="#333c30"/><path d="M111 62q39-13 78 0v12q-39-12-78 0Z" fill="#b9dd48"/><path d="M132 82h1m34 0h1" stroke="#30382b" stroke-width="7" stroke-linecap="round"/><path class="coach-smile" d="M138 98q12 12 24 0" stroke="#865a40" stroke-width="4" stroke-linecap="round" fill="none"/><circle cx="123" cy="94" r="6" fill="#e5a58c" opacity=".6"/><circle cx="177" cy="94" r="6" fill="#e5a58c" opacity=".6"/><path d="m138 184 9-15v10h15l-11 17v-11Z" fill="#334521"/></g></svg>`;
function coachWelcome(){
  return `<section class="coach-welcome"><div class="coach-portrait">${coachCharacter}<span class="coach-name">COACH K / LOCAL GUIDE</span></div><div class="coach-bubble"><div class="eyebrow">MEET YOUR TRAINING PARTNER</div><h2>你好，我是 K 教练。</h2><p>告诉我你的目标、经验和时间。我会一起帮你选运动、找器材，把训练步骤讲清楚。</p><div class="coach-identity">虚构角色 · 本地推荐助手</div></div></section>`;
}
function coachView(){
  return heading('YOUR LOCAL FITNESS COACH','今天，怎么练？','选择目标和经验，获取活动、器材与使用指南。')+`<div class="coach-layout"><div class="coach-training"><section class="panel"><div class="form-grid">${select('coach_goal','训练目标',[['strength','基础力量'],['cardio','户外有氧'],['mobility','灵活与核心']])}${select('coach_level','运动经验',[['beginner','刚刚开始'],['regular','规律运动']])}${field('coach_minutes','可用时间（分钟）','number',30)}</div>${button('coach_recommend','','生成我的建议','primary')}</section><div id="coach-narration" aria-live="polite"></div><div id="coach-result">${coachResult?coachResultView(coachResult):empty('选好目标，开始你的第一份运动计划。')}</div></div><div class="coach-side">${coachWelcome()}</div></div>`;
}
function coachResultView(result){
  return `<section class="panel"><h2>你的训练安排</h2><p class="muted">${text(result.summary)}</p><p>${text(result.focus)}</p><div class="stats">${Object.entries(result.plan).map(([key,value])=>`<div class="stat"><small>${{warmup:'热身',training:'训练',cooldown:'放松'}[key]}</small><p>${text(value)}</p></div>`).join('')}</div><p class="notice warning">${text(result.safety)}</p></section><section class="panel"><h2>推荐器材与使用指南</h2>${result.equipment.map(e=>`<div class="coach-guide"><div class="panel-head"><h3>${userText(e.name)}</h3>${button('reserve',e.id,'预约器材 →')}</div><p class="meta">${text(e.asset)} · ${text(e.title)}</p><p>${text(e.preparation)}</p><ol>${e.steps.map(step=>`<li>${text(step)}</li>`).join('')}</ol><p class="notice">${text(e.caution)}</p></div>`).join('')||empty('当前没有匹配的在役器材，可先进行轻松步行和徒手热身。')}</section><section class="panel"><h2>可以参加的活动</h2>${result.activities.map(a=>`<div class="row"><div><strong>${userText(a.title)}</strong><span>${text(a.difficulty)}</span> · ${date(a.start)}</div>${button('activity',a.id,'活动详情')}</div>`).join('')||empty('当前没有符合条件的开放活动，请稍后查看。')}</section>`;
}
function activityCard(activity){
  const status = activity.status==='published' ? '<span class="activity-status">正在招募</span>' : badge(activity.status);
  return `<article class="card activity-card">
    <h3>${userText(activity.title)}</h3>
    <div class="listing-tags"><span>${text(activity.difficulty)}</span> · ${status}</div>
    <div class="listing-details">
      <div>${date(activity.start)} — ${date(activity.end)}</div>
      <div>${userText(activity.place)}</div>
    </div>
    <div class="card-footer">
      <small>${activity.enrolled} / ${activity.capacity} 人已报名</small>
      ${button('activity',activity.id,'查看活动 →')}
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
}
function equipmentCard(item,caption){
  return `<article class="card equipment-card">
    <div class="equipment-thumb" aria-hidden="true">${gearArt(item.type)}</div>
    <div class="equipment-card-body">
      <h3>${userText(item.name)}</h3>
      <div class="listing-tags">${userText(item.asset)} · <span>${label(item.status)}</span></div>
      <div class="listing-details">${userText(item.place)}</div>
      <div class="card-footer">${button('reserve',item.id,caption)}</div>
    </div>
  </article>`;
}
function activitiesView(){
  const gear=state.equipment.filter(e=>e.status==='active' && !e.locked);
  const metrics = [
    ['activities','正在招募的活动','浏览正在招募的活动',state.momentum.open_activities],
    ['gear','在役共享装备','探索在役共享装备',state.momentum.active_equipment],
    ['registrations','我的有效报名','查看我的有效报名',state.momentum.active_registrations],
    ['reservations','我的待取用装备','查看我的待取用装备',state.momentum.pickup_reservations]
  ];
  return `<section class="hero flow-hero" id="top">
    <div class="hero-grid" aria-hidden="true"></div>
    <div class="hero-copy">
      <h1><span class="hero-intro">你的力量，从这里开始</span> <span class="hero-title">装备共享。</span> <span class="hero-title accent-text">力量，不设限。</span></h1>
      <div class="hero-actions"><a class="primary" href="#sessions" data-section-link="sessions"><span>浏览活动</span><span aria-hidden="true">↓</span></a><button class="ghost" data-page="equipment"><span>探索健身器材</span><span aria-hidden="true">↗</span></button></div>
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
  <section class="home-section session-overview">
    <div class="section-heading"><h2>活动与预约概览</h2><button data-page="records"><span>查看我的行程</span> ↗</button></div>
    <div class="momentum-cards">${metrics.map(([route,name,action,value])=>`<button class="momentum-card" data-momentum-route="${route}" aria-label="${action}" aria-describedby="metric-${route}"><span>${name}</span><strong id="metric-${route}">${new Intl.NumberFormat(I18n.language).format(value)}</strong><span aria-hidden="true">↗</span></button>`).join('')}</div>
  </section>
  <section class="home-section flow-section" id="flow"><div class="flow-intro" data-reveal><div class="eyebrow">A LITTLE GUIDANCE. A LOT OF POTENTIAL.</div><h2><span>从想练，</span><br><span class="accent-text">到开始练。</span></h2><p>让器材、指导和伙伴，一路就位。</p><div class="flow-tabs" role="tablist" aria-label="训练准备步骤">${[['选目标','找到自己的节奏'],['选器材','合适的，才是好的'],['学用法','每一次动作都有底气']].map(([title,subtitle],i)=>`<button class="flow-tab ${i===0?'selected':''}" data-flow-step="${i}" id="flow-tab-${i}" role="tab" aria-selected="${i===0}" aria-controls="flow-stage-${i}" tabindex="${i===0?0:-1}"><span class="step-number">0${i+1}</span><span><strong>${title}</strong><small>${subtitle}</small></span><span class="step-arrow">↗</span></button>`).join('')}</div></div><div class="flow-stage-wrap" data-reveal>
  <section class="flow-stage" id="flow-stage-0" role="tabpanel" aria-labelledby="flow-tab-0"><div class="stage-meta"><span>01 / FIND YOUR FOCUS</span><span class="status-dot"></span></div><h3>今天，想怎样变强？</h3><p>从力量、户外有氧到灵活与核心，为自己的状态选一个起点。</p><div class="focus-visual"><span>STRENGTH</span><div>${muscleArt}</div><span>MOBILITY & CORE</span></div><button class="primary" data-page="coach"><span>和运动助手一起规划</span> ↗</button></section>
  <section class="flow-stage" id="flow-stage-1" role="tabpanel" aria-labelledby="flow-tab-1" hidden><div class="stage-meta"><span>02 / FIND YOUR GEAR</span><span class="status-dot"></span></div><h3>好器材，不必独自拥有。</h3><p>查看实际在役器材，选择借用时段；预约成功后，线下核验取用。</p><div class="stage-gear">${dumbbellArt}<span>SHARE THE GEAR.<br>OWN THE EFFORT.</span></div><button class="primary" data-page="equipment"><span>去选择器材</span> ↗</button></section>
  <section class="flow-stage" id="flow-stage-2" role="tabpanel" aria-labelledby="flow-tab-2" hidden><div class="stage-meta"><span>03 / MOVE WITH CONFIDENCE</span><span class="status-dot"></span></div><h3>先学会，再练好。</h3><p>了解使用前检查、动作步骤与注意事项；取用时请领队现场示范。</p><ol class="guide-preview"><li><b>01</b><span>使用前，检查器材状态</span></li><li><b>02</b><span>从可控的轻强度开始</span></li><li><b>03</b><span>使用后，清洁并验收归还</span></li></ol><button class="primary" data-page="coach"><span>查看使用指南</span> ↗</button></section></div></section>
  <section class="home-section gear-preview" id="gear" aria-labelledby="gear-title"><div class="section-heading"><h2 id="gear-title" tabindex="-1">共享器材</h2><button data-page="equipment"><span>查看全部器材</span> ↗</button></div>${gear.length?`<div class="grid equipment-grid">${gear.slice(0,3).map(e=>equipmentCard(e,'预约器材 →')).join('')}</div>`:empty('暂时没有在役装备')}</section>
  <section class="closing-section" data-reveal><div class="eyebrow">NO PERFECT START. JUST YOUR NEXT MOVE.</div><h2><span>下一步，</span><span class="accent-text">现在开始。</span></h2><p>选一件器材，加入一次活动，把想法变成行动。</p><div class="hero-actions"><button class="primary" data-page="equipment"><span>探索健身器材</span> ↗</button><button class="ghost" data-page="coach"><span>先问问运动助手</span> ✦</button></div></section>`;
}
let gearType='';
function equipmentView(){
  const list=state.equipment.filter(e=>e.status==='active' && !e.locked && (!gearType || e.type===gearType));
  return `<section class="equipment-catalog" aria-labelledby="equipment-title">
    <div class="page-title"><h1 id="equipment-title">健身器材</h1>${button('reserve','','预约装备','primary')}</div>
    <div class="catalog-filter">${select('catalog_type','装备类型',[['','全部'],...Array.from(new Set(state.equipment.map(e=>e.type))).map(t=>[t,t])],gearType)}</div>
    ${list.length?`<div class="grid equipment-grid">${list.map(e=>equipmentCard(e,'选择时段 →')).join('')}</div>`:empty('暂时没有在役装备')}
  </section>`;
}
function reservationRow(r,leader=false){
  const open=['borrowed','overdue'].includes(r.status);
  const batch=state.batches?.[r.batch];
  const replacement=state.replacements.find(x=>x.reservation_id===r.id && x.status==='pending');
  const handover=r.handover?.place ? '<br>'+userText(r.handover.place) : '';
  const received=r.received ? '<br>实际交回 '+date(r.received)+(r.returned?' · 验收完成 '+date(r.returned):'') : '';
  const batchInfo=batch?.total>1 ? '<br>整批 '+label(batch.status)+(batch.partial_cancelled?' · 部分取消':'')+(batch.partial_borrowed?' · 部分借出':'')+' · '+Object.entries(batch.counts).map(([status,count])=>label(status)+' '+count).join(' / ') : '';
  return `<div class="row"><div><strong>${userText(r.handover?.name||r.equipment_name)} ${badge(r.pending_inspection?'pending_inspection':r.status)}</strong><div class="meta">${leader?userText(r.user_name)+' · ':''}预约 #${r.id} · ${r.registration_id?'关联报名 #'+r.registration_id:'独立预约'}<br>${date(r.start)} → ${date(r.end)}${handover}${received}${batchInfo}${r.risk?'<br><span class="danger">'+text(r.risk)+'</span>':''}${r.note?'<br>'+userText(r.note):''}</div></div><div class="actions">${!leader&&r.status==='reserved'?button('cancel_reservation',r.id,'取消预约'):''}${!leader&&replacement?button('accept_replacement',replacement.id,'处理换装提议'):''}${!leader&&state.user.active&&open?button('report_damage',r.id,'报告损坏'):''}${!leader&&r.status==='completed'?button('reservation_evidence',r.id,'补充归还证据'):''}${leader&&['reserved','borrowed','overdue'].includes(r.status)?button('reservation_contact',r.id,'业务联系'):''}${leader&&r.status==='reserved'?button('borrow',r.id,'确认借出','primary')+button('flag_equipment_terms',r.id,'标记交接异常'):''}${leader&&open?button('receive_return',r.id,r.received?'更正交回时间':'登记实物交回')+button('return',r.id,'归还验收','primary'):''}</div></div>`;
}
function registrationActions(r) {
  if(r.status!=='registered') return '';
  const pending=state.cancellation_requests.find(x=>x.registration_id===r.id && x.status==='pending');
  if(pending) return badge('pending')+button('cancellation_evidence',pending.id,'补充证据');
  const left=new Date(state.activities.find(a=>a.id===r.activity_id)?.start)-Date.now();
  if(left<=0) return '';
  return left<86400000 ? button('request_cancellation',r.id,'申请例外取消') : button('cancel_registration',r.id,'取消报名');
}
function taskRow(caption, action, id, title) {
  return `<div class="row"><span>${text(caption)}</span>${button(action,id,title)}</div>`;
}
function evidenceLinks(record) {
  return (record?.evidence_files||[]).map(id=>`<p><a href="/api/evidence?id=${id}" target="_blank" rel="noopener">查看证据图片 #${id}</a></p>`).join('');
}
function workspaceActions(admin) {
  const rows=[];
  for(const transfer of state.transfers.filter(x=>x.status==='pending')) {
    if(admin && transfer.confirmed) rows.push(taskRow('责任移交 #'+transfer.id,'approve_transfer',transfer.id,'审批移交'));
    if(!admin && !transfer.confirmed) rows.push(taskRow('责任移交 #'+transfer.id,'confirm_transfer',transfer.id,'确认接收清单'));
  }
  for(const item of state.cancellation_requests.filter(x=>x.status==='pending')) rows.push(taskRow('例外取消申请 #'+item.id,admin?'review_cancellation':'view_cancellation',item.id,admin?'处理申请':'查看申请'));
  if(admin) {
    for(const item of state.capacity_requests.filter(x=>x.status==='pending')) rows.push(taskRow('活动 #'+item.activity_id+' 调整至 '+item.capacity+' 人','review_capacity',item.id,'处理名额申请'));
    for(const item of state.replacements.filter(x=>x.status==='accepted')) rows.push(taskRow('预约 #'+item.reservation_id+' 已同意换装','apply_replacement',item.id,'执行换装'));
    for(const item of state.failed_notifications) rows.push(taskRow('通知 #'+item.id+' 投递失败','retry_notification',item.id,'重试通知'));
    for(const item of state.scheduled_failures) rows.push(taskRow('状态更新失败 '+item.request_id,'retry_task','','重试状态更新'));
  }
  if(state.due_soon?.length) rows.push(taskRow('未来 24 小时待归还 '+state.due_soon.length+' 件','due_soon','','查看待归还'));
  return rows.join('');
}
function recordsView(){
  const registrations=state.registrations.filter(r=>r.user_id===state.user.id);
  const reservations=state.reservations.filter(r=>r.user_id===state.user.id);
  return heading('MY OUTDOOR PLANS','我的行程与装备','报名不自动占用装备；请为你的行程单独完成装备预约。')+`<section class="panel" id="my-registrations"><h2>活动报名</h2>${registrations.map(r=>`<div class="row"><div><strong>${userText(r.title)} ${badge(r.status)}</strong><span class="meta">报名 #${r.id} · ${date(r.created)}</span></div><div class="actions">${button('activity',r.activity_id,'活动详情')}${registrationActions(r)}${state.user.active&&['registered','checked_in'].includes(r.status)?button('linked_reserve',r.id,'关联装备','primary'):''}</div></div>`).join('')||empty('还没有报名记录，去发现一场活动吧。')}</section><section class="panel" id="my-equipment"><h2>装备预约与借还</h2>${reservations.map(r=>reservationRow(r)).join('')||empty('还没有装备预约')}</section>`;
}
function messagesView(){
  const restrictions=state.restrictions.filter(r=>r.user_id===state.user.id&&!r.revoked&&new Date(r.end)>new Date());
  return heading('MESSAGES & TRUST','每个进展，都有回音','查看站内通知、违规依据与申诉处理结果。')+restrictions.map(r=>`<div class="notice warning">新增报名与预约受限：${date(r.start)} — ${date(r.end)}。归还、查询和申诉不受影响。</div>`).join('')+`<div class="split"><section class="panel"><h2>站内通知</h2>${state.user.active?button('contact_settings','','验证备用联系方式')+button('reminder_preference','',state.reminder_preference?'关闭普通提醒':'开启普通提醒'):''}${button('operation_lookup','','查询操作结果')}${state.notifications.map(n=>`<div class="row"><div><p data-notification="${text(n.message_key||'legacy.text')}" data-params="${text(n.message_params||'{}')}" data-fallback="${text(n.message)}">${text(n.message)}</p><span class="meta">${date(n.created)} · ${n.read?'已读':'未读'}</span></div>${!n.read?button('read_notification',n.id,'已读'):''}</div>`).join('')||empty('暂时没有新消息')}</section><section class="panel"><h2>信用与申诉</h2>${state.violations.filter(v=>v.user_id===state.user.id).map(v=>`<div class="row"><div><strong>${label(v.kind)} ${badge(v.status)}</strong><p class="small">${userText(v.evidence)}</p><div class="meta">发生于 ${date(v.event_time)}</div>${state.appeals.filter(a=>a.violation_id===v.id).map(a=>`<p class="small">申诉：${label(a.status)} ${userText(a.decision||'')}</p>`).join('')}</div>${v.status==='effective'?button('violation_detail',v.id,'查看违规详情'):''}</div>`).join('')||empty('暂无违规记录，请继续文明参与。')}</section></div>`;
}
function leaderView(){
  const mine=state.activities.filter(a=>a.owner_id===state.user.id);
  return heading('LEADER WORKSPACE','把每一次出发，安排妥当','活动组织、参与者管理与装备交接，集中处理。',button('new_activity','','创建活动','primary'))+`<section class="panel"><h2>我负责的活动</h2>${mine.map(a=>`<div class="row"><div><strong>${userText(a.title)} ${badge(a.status)}</strong><div class="meta">${date(a.start)} · ${a.enrolled}/${a.capacity} 人${a.reason?'<br>处理意见：'+userText(a.reason):''}</div></div><div class="actions">${button('roster',a.id,'名单 / 签到')}${a.status==='draft'?button('edit_activity',a.id,'编辑')+button('submit_activity',a.id,'提交审核','primary'):''}${a.status==='published'?button('change_capacity',a.id,'调整名额'):''}${a.status==='published'&&!a.enrolled?button('unpublish_activity',a.id,'下架修改'):''}${!['ended','cancelled'].includes(a.status)?button('cancel_activity',a.id,'取消 / 中止','danger'):''}${button('copy_activity',a.id,'复制为新草稿')}</div></div>`).join('')||empty('先创建你的第一场活动')}</section><section class="panel"><div class="panel-head"><h2>我管辖的装备</h2>${button('new_equipment','','登记装备')}</div>${state.equipment.filter(e=>e.owner_id===state.user.id).map(e=>`<div class="row"><div><strong>${userText(e.name)} ${badge(e.status)}</strong><span class="meta">${userText(e.asset)} · ${userText(e.place)}${e.reason?' · '+userText(e.reason):''}</span></div><div class="actions">${button('edit_equipment',e.id,'编辑资料')}${e.status==='draft'||state.equipment_revisions.some(x=>x.equipment_id===e.id&&x.status==='draft')?button('submit_equipment',e.id,'提交审核'):''}${['active','maintenance'].includes(e.status)?button('equipment_state',e.id,'更新状态'):''}</div></div>`).join('')||empty('暂无管辖装备')}</section><section class="panel"><h2>装备交接队列</h2>${workspaceActions(false)}${state.reservations.filter(r=>r.owner_id===state.user.id).map(r=>reservationRow(r,true)).join('')||empty('暂无交接记录')}</section>`;
}
function adminView(){
  return heading('OPERATIONS CONSOLE','有序协同，安心出发','审核发布内容，处理违规申诉，管理人员与责任移交。')+`<section class="panel"><h2>待审核活动</h2>${state.activities.filter(a=>a.status==='pending').map(a=>`<div class="row"><div><strong>${userText(a.title)}</strong><span class="meta">${userText(a.owner_name)} · ${date(a.start)}</span></div><div class="actions">${button('activity',a.id,'完整详情')}${button('review_activity',a.id,'审核','primary')}</div></div>`).join('')||empty('当前没有待审核活动')}</section><section class="panel"><h2>待审核装备</h2>${state.equipment_revisions.filter(x=>x.status==='pending').map(x=>taskRow('装备资料版本 #'+x.id,'review_equipment_revision',x.id,'查看并审核')).join('')}${state.equipment.filter(e=>e.status==='pending').map(e=>`<div class="row"><div><strong>${userText(e.name)} · ${userText(e.asset)}</strong><p class="meta">${userText(e.description)}<br>${userText(e.place)} · ${date(e.available_from)} → ${date(e.available_to)}<br>负责人：${userText(e.owner_name)}</p></div>${button('review_equipment',e.id,'审核','primary')}</div>`).join('')||empty('当前没有待审核装备')}</section><div class="split"><section class="panel"><h2>违规核定</h2>${state.violations.filter(v=>v.status==='pending').map(v=>`<div class="row"><div><strong>#${v.id} ${label(v.kind)} · 用户 #${v.user_id}</strong><p class="small">${userText(v.evidence)}</p></div>${button('review_violation',v.id,'核定')}${button('classify_violation',v.id,'违规分类')}</div>`).join('')||empty('没有待核定违规')}</section><section class="panel"><h2>申诉处理</h2>${state.appeals.filter(a=>a.status==='pending').map(a=>`<div class="row"><div><strong>申诉 #${a.id} · 违规 #${a.violation_id}</strong><p class="small">${userText(a.reason)}</p></div>${button('review_appeal',a.id,'裁定')}</div>`).join('')||empty('没有待处理申诉')}</section></div><section class="panel"><h2>人员与权限</h2>${button('create_admin','','创建管理员')}${state.users.map(u=>`<div class="row"><div><strong>${userText(u.name)}</strong><span class="meta">用户 #${u.id} · ${label(u.role)} · ${u.active?'启用':'停用'}</span></div>${u.role!=='admin'?button('manage_user',u.id,'管理权限'):''}</div>`).join('')}</section><section class="panel"><h2>调度异常与责任管理</h2><div class="actions">${button('transfer','','移交活动 / 装备责任')}${button('set_independent_limit','','独立预约借期')}${button('equipment_locks','','临时锁定装备')}${button('course_review','','证据保留与清理')}</div>${workspaceActions(true)}${state.activities.filter(a=>['published','running'].includes(a.status)).map(a=>`<div class="row"><span>${userText(a.title)}</span>${button('cancel_activity',a.id,'取消 / 中止活动')}</div>`).join('')}${state.reservations.filter(r=>r.risk&&r.status==='reserved').map(r=>`<div class="row"><div>预约 #${r.id} · ${userText(r.equipment_name)}<p class="danger small">${text(r.risk)}</p></div><div class="actions">${button('cancel_reservation',r.id,'取消异常预约')}${button('propose_replacement',r.id,'提议换装')}</div></div>`).join('')}</section>`;
}
let auditFilters={},auditOffset=0;
async function showAudits(){
  const rows=await api('audit?'+new URLSearchParams({...auditFilters,offset:auditOffset}));
  const zh=I18n.language!=='en';
  document.querySelector('#report').innerHTML=`<div class="actions">${button('audit_previous','',zh?'上一页':'Previous page')}${auditOffset+1} – ${auditOffset+rows.length}${rows.length===100?button('audit_next','',zh?'下一页':'Next page'):''}</div><div class="table-wrap"><table><thead><tr><th>${zh?'时间':'Time'}</th><th>${zh?'操作人':'Actor'}</th><th>${zh?'动作':'Action'}</th><th>${zh?'对象':'Object'}</th><th>${zh?'摘要':'Summary'}</th><th>${zh?'请求编号':'Request ID'}</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${date(r.created)}</td><td>#${r.actor_id} ${I18n.t(label(r.role))}</td><td><span data-i18n-key="${text(r.action)}">${text(r.action)}</span></td><td><span data-i18n-key="${text(r.object_type)}">${text(r.object_type)}</span> #${r.object_id}</td><td>${text(r.summary)}</td><td>${text(r.request_id)}</td></tr>`).join('')}</tbody></table></div>`;
}
function auditView(){return heading('TRACEABLE OPERATIONS','审计与业务统计','按事件发生时间核对业务；周为周一至周日，月为自然月。')+`<section class="panel"><div class="actions">${button('weekly','','查看本周统计','primary')}${button('monthly','','查看本月统计')}${button('audit_query','','查询操作审计')}</div><div id="report"><p class="muted">请选择统计周期，或按操作人、对象和时间查询审计。</p></div></section>`;}

function showActivity(id){
  const a=state.activities.find(a=>a.id===id);
  const registration=state.registrations.find(r=>r.activity_id===id&&r.user_id===state.user.id&&r.status!=='cancelled');
  dialog(a.title,`${badge(a.status)}<dl class="detail-list"><dt>活动说明</dt><dd>${userText(a.description)}</dd><dt>路线</dt><dd>${userText(a.route)}</dd><dt>集合地点</dt><dd>${userText(a.place)}</dd><dt>时间（北京时间）</dt><dd>${date(a.start)} → ${date(a.end)}</dd><dt>报名截止</dt><dd>${date(a.deadline)}</dd><dt>难度 / 名额 / 负责人</dt><dd><span>${text(a.difficulty)}</span> · ${a.enrolled}/${a.capacity} · ${userText(a.owner_name)}</dd><dt>安全须知</dt><dd>${userText(a.safety)}</dd></dl><p class="notice warning">距活动开始至少 24 小时可直接取消。开始前不足 24 小时可提交例外取消申请，由管理员裁定。报名成功后仍须单独预约装备。</p>${registration?'<p>你已报名，前往“我的行程”预约关联装备。</p>':''}`,a.status==='published'&&!registration?()=>command('register',{id}):null,'确认报名');
}
function editActivity(id,copy=false){
  const a=state.activities.find(a=>a.id===id)||{};
  const start=a.start||new Date(Date.now()+3*86400000).toISOString();
  const end=a.end||new Date(Date.now()+3*86400000+5*3600000).toISOString();
  dialog(copy?'复制为新活动草稿':id?'编辑活动草稿':'创建活动草稿',field('title','活动标题','text',a.title)+area('description','活动说明',a.description)+area('route','路线',a.route)+field('place','集合地点','text',a.place)+`<div class="form-grid">${field('start','开始时间 · 北京时间','datetime-local',local(start))}${field('end','结束时间 · 北京时间','datetime-local',local(end))}${field('deadline','报名截止 · 北京时间','datetime-local',local(a.deadline||start))}${field('capacity','人数上限','number',a.capacity||12)}</div>`+select('difficulty','难度',[['入门','入门'],['轻松','轻松'],['进阶','进阶']],a.difficulty)+area('safety','安全提示',a.safety),data=>command('save_activity',{...data,id:copy?undefined:id,capacity:Number(data.capacity),start:zoned(data.start),end:zoned(data.end),deadline:zoned(data.deadline)}),'保存草稿');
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
    const details = selected.map(item=>`<div class="booking-item">
      <strong>${userText(item.name)}</strong>
      <div>${userText(item.place)}</div>
      <div><span>负责人：</span> ${userText(item.owner_name)}</div>
      ${item.description?`<div>${userText(item.description)}</div>`:''}
    </div>`).join('');
    dialog(a?'为活动预约装备':'预约共享装备',`${details}${a?'<p>关联活动：'+userText(a.title)+'</p>':''}${field('start','取用时间 · 北京时间','datetime-local',local(start))}${field('end','应还时间 · 北京时间','datetime-local',local(end))}<p class="notice">装备采用线下交接，无支付和押金。不同预约可首尾衔接；逾期未还的装备暂停新增预约。</p><p class="small muted">可多选；任一装备冲突时全部失败，不产生部分占用。</p>`,data=>{
      let selectedStart=zoned(data.start), selectedEnd=zoned(data.end);
      if(a && data.start===local(a.start)) selectedStart=a.start;
      if(a && data.end===local(end)) selectedEnd=a.end;
      return command('reserve',{start:selectedStart,end:selectedEnd,registration_id:registrationId,equipment_ids:ids});
    });
    const notice=document.createElement('p');notice.className='notice';notice.setAttribute('aria-live','polite');
    const check=document.createElement('button');check.type='button';check.textContent=I18n.t('检查所选器械可用性');
    check.onclick=async()=>{
      check.disabled=true;
      try{
        const start=zoned(modal.querySelector('[name=start]').value),end=zoned(modal.querySelector('[name=end]').value);
        const available=await api('availability?'+new URLSearchParams({start,end}));
        notice.textContent=I18n.t(ids.every(id=>available.some(e=>e.id===id))?'所选器械当前可预约；提交时仍会重新校验。':'所选器械有冲突或不在服务时段，请调整时间或更换器械。');
      }catch(error){notice.textContent=error.message;}finally{check.disabled=false;}
    };
    modal.querySelector('#modal-body').append(check,notice);
  }
  if(equipmentId && equipment.some(e=>e.id===equipmentId))return chooseTime([equipmentId]);
  dialog('先选择器械',`${select('equipment_choice','健身器材',equipment.map(e=>[e.id,e.name+' · '+e.asset]))}<details><summary>其他器械（可选）</summary>${equipment.map(e=>`<label class="check-row"><input type="checkbox" name="extra_equipment" value="${e.id}"><span>${userText(e.name)}</span></label>`).join('')}</details><p class="small muted">选择器械后，再选择取还时间。</p>`,async data=>{const ids=[...new Set([Number(data.equipment_choice),...Array.from(document.querySelectorAll('[name=extra_equipment]:checked'),el=>Number(el.value))])];return {afterRefresh:()=>chooseTime(ids)};},'下一步：选择时间');
}

function roster(id){
  const a=state.activities.find(a=>a.id===id),rows=state.registrations.filter(r=>r.activity_id===id);
  const reservations=state.reservations.filter(r=>rows.some(reg=>reg.id===r.registration_id));
  dialog('参与名单 · '+a.title,`<a href="/api/roster?id=${id}&lang=${I18n.language}" download="roster-${id}.csv">导出脱敏名单 CSV ↗</a>${rows.map(r=>`<div class="row"><div><strong>${userText(r.user_name)} ${badge(r.status)}</strong><span class="meta">报名 #${r.id}</span></div><div class="actions">${button('view_contact',r.id,'业务联系')}${r.status==='registered'?button('checkin',r.id,'登记签到'):''}${r.status==='checked_in'?button('checkin',r.id,'更正签到')+button('complete_registration',r.id,'确认完成'):''}${r.status==='registered'&&a.status==='ended'?button('report_absence',r.id,'提交缺席证据'):''}</div></div>`).join('')||empty('暂无报名')}<h3>关联装备准备情况</h3>${reservations.map(r=>`<p class="small">${r.user_name?userText(r.user_name):'报名 #'+r.registration_id} · ${userText(r.equipment_name)} · ${label(r.status)} ${text(r.risk||'')}</p>`).join('')||'<p class="muted">暂无关联装备预约</p>'}`,null);
}
async function handle(action,id){
  if(action==='coach_recommend'){
    const container=document.querySelector('#coach-result');
    try{
      coachResult=await api('coach',{goal:document.querySelector('[name=coach_goal]').value,level:document.querySelector('[name=coach_level]').value,minutes:Number(document.querySelector('[name=coach_minutes]').value),language:I18n.language});
      container.innerHTML=coachResultView(coachResult);
      document.querySelector('#coach-narration').innerHTML=`<div class="coach-explanation"><span class="coach-mini">✦ K</span><div><strong>${I18n.language==='en'?'Let’s take it one step at a time.':'我们一步一步来。'}</strong><p>${text(coachResult.focus)} · ${text(coachResult.plan.warmup)} → ${text(coachResult.plan.training)} → ${text(coachResult.plan.cooldown)}</p></div></div>`;
      document.querySelector('.coach-welcome')?.classList.add('is-explaining');
    }catch(error){toast(error.message);}
    return;
  }
  if(action==='logout'){await api('logout',{});state=null;page='activities';filter='全部';search='';renderAuth();return;}
  if(action==='activity'){
    if(!state.activities.some(a=>a.id===id))state.activities.push(await api('activity?id='+id));
    return showActivity(id);
  }
  if(action==='new_activity'||action==='edit_activity'||action==='copy_activity')return editActivity(id,action==='copy_activity');
  if(action==='new_equipment'||action==='edit_equipment')return editEquipment(id);
  if(action==='reserve')return reserve(id);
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
    const replacement=action==='accept_replacement'?state.replacements.find(x=>x.id===id):null;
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
    const pending=state.appeals.find(item=>item.violation_id===id && item.status==='pending');
    return dialog('违规详情',`<p>${label(v.kind)} ${badge(v.status)}</p><p>${userText(v.evidence)}</p><p>发生于 ${date(v.event_time)}</p>
      ${restrictions.map(r=>`<p>限制期间 ${date(r.start)} — ${date(r.end)}${r.revoked?' · 已撤销':''}</p>`).join('')}
      ${deadline?`<p>申诉截止 ${date(deadline)}</p>`:''}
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
    return dialog('登记实物交回',field('received','实际交回时间 · 北京时间','datetime-local',local(r.received||new Date()),false)+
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
  if(action==='weekly'||action==='monthly'){
    const beijing=new Date(Date.now()+8*3600000);let start=new Date(beijing),end;
    start.setUTCHours(0,0,0,0);
    if(action==='weekly'){start.setUTCDate(start.getUTCDate()-(start.getUTCDay()+6)%7);end=new Date(start.getTime()+7*86400000);}
    else{start.setUTCDate(1);end=new Date(start);end.setUTCMonth(end.getUTCMonth()+1);}
    const from=new Date(start.getTime()-8*3600000).toISOString(),to=new Date(end.getTime()-8*3600000).toISOString();
    const stats=await api('statistics?'+new URLSearchParams({start:from,end:to}));
    document.querySelector('#report').innerHTML=`<p class="meta">北京时间 ${date(from)} 至 ${date(to)}（不含终点）</p><div class="stats">${Object.entries(stats).map(([name,count])=>`<div class="stat"><small>${name}</small><b>${count}</b></div>`).join('')}</div><p class="small muted">发布按首次发布时间；报名按成功记录（含后来取消）；借还按完成时间；违规按发生时间且当前生效。</p>`;return;
  }
  if(action==='audit_previous'||action==='audit_next'){auditOffset=Math.max(0,auditOffset+(action==='audit_next'?100:-100));await showAudits();return;}
  if(action==='audit_query')return dialog('查询审计',field('actor_id','操作人 ID（可选）','number','',false)+select('type','对象类型',[['','全部'],['activities','活动'],['equipment','装备'],['reservations','预约'],['registrations','报名'],['review_violation','违规核定'],['review_appeal','申诉裁定']])+field('id','对象 ID（可选）','number','',false)+field('start','起始时间（可选，北京时间）','datetime-local','',false)+field('end','结束时间（可选，北京时间）','datetime-local','',false),async data=>{
    auditFilters={...data,start:zoned(data.start),end:zoned(data.end)};auditOffset=0;return {afterRefresh:showAudits};
  });
  await command(action,{id});await refresh();toast('操作成功');
}
function revealSection(id, behavior){
  const section = document.getElementById(id);
  if (!section) return;
  if (id !== 'app-main') history.replaceState(null,'','#'+id);
  (section.querySelector('h2[tabindex]') || section).focus({preventScroll:true});
  section.scrollIntoView({behavior,block:'start'});
}

document.addEventListener('click',async event=>{
  const sectionLink = event.target.closest('a[data-section-link]');
  if (sectionLink && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    const section = sectionLink.dataset.sectionLink;
    if (section === 'sessions' && page !== 'activities') {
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
  if(target.hasAttribute('data-language') && page==='coach' && coachResult){await handle('coach_recommend');return;}
  if(target.dataset.scroll){const behavior=reducedMotion.matches?'instant':'smooth';if(target.dataset.scroll==='top')window.scrollTo({top:0,behavior});else document.getElementById(target.dataset.scroll)?.scrollIntoView({behavior,block:'start'});return;}
  if(target.dataset.momentumRoute){
    const routes={activities:['activities','sessions'],gear:['activities','gear'],registrations:['records','my-registrations'],reservations:['records','my-equipment']};
    const [next,targetId]=routes[target.dataset.momentumRoute];
    const move=()=>revealSection(targetId,reducedMotion.matches?'instant':'smooth');
    if(page===next){move();return;}
    pendingPage=next;
    await transitionContent(()=>{page=next;filter='全部';search='';render();revealSection(targetId,'instant');});
    return;
  }
  if(target.dataset.flowStep!==undefined){selectFlowStep(Number(target.dataset.flowStep));return;}
  if(target.dataset.auth){authMode=target.dataset.auth;renderAuth();return;}
  if(target.dataset.demo){document.querySelector('[name=account]').value=target.dataset.demo+'@example.test';const password=document.querySelector('[name=password]');if(password)password.value='TrailDemo2026!';return;}
  if(target.dataset.page){if(page===target.dataset.page)return;pendingPage=target.dataset.page;await transitionContent(()=>{page=target.dataset.page;filter='全部';search='';history.replaceState(null,'','/');render();window.scrollTo({top:0,behavior:'instant'});});return;}
  if(target.dataset.filter){if(filter===target.dataset.filter)return;filter=target.dataset.filter;renderActivityResults();return;}
  if(target.dataset.action){target.disabled=true;try{await handle(target.dataset.action,Number(target.dataset.id)||undefined);}catch(error){toast(error.message);}finally{target.disabled=false;}}
});

let flowObserver;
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
    function sync(){
      trigger.replaceChildren();const caption=document.createElement('span');caption.textContent=native.selectedOptions[0].textContent;trigger.append(caption);
      const chevron=document.createElement('span');chevron.className='picker-chevron';chevron.textContent='⌄';chevron.setAttribute('aria-hidden','true');trigger.append(chevron);
      menu.replaceChildren();
      [...native.options].forEach(option=>{
        const choice=document.createElement('button');choice.type='button';choice.setAttribute('role','option');choice.setAttribute('aria-selected',String(option.selected));choice.className='picker-option';choice.tabIndex=-1;
        const name=document.createElement('span');name.textContent=option.textContent;choice.append(name);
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

function setupFlowMotion(){
  flowObserver?.disconnect();
  setupHomeMotion();
  updateScrollProgress();
  const nodes=document.querySelectorAll('[data-reveal]');
  if(reducedMotion.matches || !('IntersectionObserver' in window)) return;
  flowObserver=new IntersectionObserver(entries=>{
    for(const entry of entries)if(entry.isIntersecting){entry.target.classList.add('is-visible');flowObserver.unobserve(entry.target);}
  },{threshold:.08,rootMargin:'0px 0px 35px 0px'});
  for(const node of nodes){
    if(node.getBoundingClientRect().top>innerHeight){node.classList.add('will-reveal');flowObserver.observe(node);}
  }
}
function updateScrollProgress(){
  const bar=document.querySelector('.scroll-progress');
  if(bar)bar.style.transform=`scaleX(${Math.min(1,scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight))})`;
  progressFrame=0;
}
window.addEventListener('scroll',()=>{if(!progressFrame)progressFrame=requestAnimationFrame(updateScrollProgress);},{passive:true});
reducedMotion.addEventListener('change',()=>{
  resetHomeMotion();
  if (reducedMotion.matches) {
    flowObserver?.disconnect();
    document.querySelectorAll('.will-reveal').forEach(node=>node.classList.add('is-visible'));
  } else {
    setupHomeMotion();
  }
});
function selectFlowStep(index,focus=false){
  document.querySelectorAll('[data-flow-step]').forEach((tab,i)=>{
    const selected=i===index;tab.classList.toggle('selected',selected);tab.setAttribute('aria-selected',String(selected));tab.tabIndex=selected?0:-1;
    if(selected&&focus)tab.focus();
  });
  document.querySelectorAll('.flow-stage').forEach((panel,i)=>{
    panel.hidden=i!==index;
    if(i===index&&!reducedMotion.matches){
      panel.animate([{opacity:0,transform:'translateX(24px) scale(.97)'},{opacity:1,transform:'translateX(0) scale(1)'}],{duration:520,easing:'cubic-bezier(.16,1,.3,1)'});
      panel.querySelectorAll('h3,p,.focus-visual,.stage-gear,.guide-preview,.primary').forEach((element,order)=>element.animate([{opacity:0,transform:'translateY(18px)'},{opacity:1,transform:'translateY(0)'}],{duration:520,delay:order*45,easing:'cubic-bezier(.16,1,.3,1)',fill:'backwards'}));
    }
  });
}
document.addEventListener('keydown',event=>{
  const tab=event.target.closest('[data-flow-step]');if(!tab)return;
  let index=Number(tab.dataset.flowStep);
  if(['ArrowRight','ArrowDown'].includes(event.key))index=(index+1)%3;
  else if(['ArrowLeft','ArrowUp'].includes(event.key))index=(index+2)%3;
  else if(event.key==='Home')index=0;else if(event.key==='End')index=2;else return;
  event.preventDefault();selectFlowStep(index,true);
});
refresh();
