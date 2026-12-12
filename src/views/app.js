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
const labels = {user:'普通用户',leader:'活动领队',admin:'公司管理员',draft:'草稿',pending:'待审核',published:'已发布',running:'进行中',ended:'已结束',cancelled:'已取消',registered:'已报名',checked_in:'已签到',completed:'已完成',active:'在役',maintenance:'维修中',retired:'已停用',reserved:'待取用',borrowed:'借用中',overdue:'逾期未还',effective:'已生效',revoked:'已撤销',supported:'已支持',rejected:'已驳回',absence:'缺席',damage:'损坏',good:'完好',damaged:'损坏'};
const text = value => String(value ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const label = value => labels[value] || value;
const userText = value => `<span data-user-content>${text(value)}</span>`;
const date = value => value ? new Intl.DateTimeFormat(I18n.language,{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(value)) : '—';
const local = value => {const d = new Date(new Date(value).getTime()+8*3600000);return d.toISOString().slice(0,16);};
const zoned = value => value ? value + ':00+08:00' : '';
const button = (action,id,caption,cls='') => `<button class="${cls}" data-action="${action}" data-id="${id}">${caption}</button>`;
const badge = value => `<span class="badge ${['pending','overdue','maintenance'].includes(value)?'warn':''}">${text(label(value))}</span>`;
const empty = message => `<div class="empty">${message}</div>`;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let transitionVersion = 0;
async function transitionContent(update, cardsOnly = false) {
  const version = ++transitionVersion;
  const current = document.querySelector(cardsOnly ? '#content .grid' : '#content');
  if (current && !reducedMotion.matches) {
    await current.animate([{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(-5px)'}],
      {duration:100,easing:'ease-out',fill:'forwards'}).finished.catch(()=>{});
  }
  if (version !== transitionVersion) return;
  update();
  const next = document.querySelector(cardsOnly ? '#content .grid' : '#content');
  if (next && !reducedMotion.matches) {
    next.animate([{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'translateY(0)'}],
      {duration:320,easing:'cubic-bezier(.22,1,.36,1)'});
  }
}

async function api(path,data) {
  const response = await fetch('/api/'+path,{method:data?'POST':'GET',headers:data?{'Content-Type':'application/json','X-Requested-With':'TrailTogether'}:{},body:data?JSON.stringify(data):undefined});
  const result = await response.json();
  if(!response.ok) { const error = new Error(`${result.error.message}\n请求编号：${result.request_id}`); error.status=response.status; throw error; }
  return result.data;
}
function toast(message) { const el=document.querySelector('#toast');el.textContent=message;el.classList.add('visible');setTimeout(()=>el.classList.remove('visible'),4500); }
async function refresh() {
  try {state=await api('state');render();}
  catch(error) {if(error.status===401){state=null;renderAuth();}else toast(error.message);}
}
function field(name,title,type='text',value='',required=true) {return `<label>${title}<input name="${name}" type="${type}" value="${text(value)}" ${required?'required':''}></label>`;}
function area(name,title,value='') {return `<label>${title}<textarea name="${name}" required>${text(value)}</textarea></label>`;}
function select(name,title,options,value='') {return `<label>${title}<select name="${name}">${options.map(([v,l])=>`<option value="${text(v)}" ${String(v)===String(value)?'selected':''}>${text(l)}</option>`).join('')}</select></label>`;}
function dialog(title,body,onSubmit,submitLabel='确认提交') {
  document.querySelector('#modal-title').textContent=title;
  document.querySelector('#modal-body').innerHTML=body;
  document.querySelector('#modal-error').textContent='';
  const submit=document.querySelector('#modal-form [type=submit]');submit.textContent=submitLabel;submit.hidden=!onSubmit;
  modalSubmit=onSubmit;modal.showModal();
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
  try {const result=await modalSubmit(Object.fromEntries(new FormData(event.target)));modal.close();await refresh();if(result?.afterRefresh)result.afterRefresh();toast('操作成功');}
  catch(error){document.querySelector('#modal-error').textContent=error.message;}
  finally{submit.disabled=false;}
};
const command=(action,data)=>api('commands/'+action,data);

function renderAuth() {
  app.innerHTML=`<div class="auth"><section class="auth-story">${brand()}<h1>借到好器材，<br>练出你的<br>下一步。</h1><p>共享健身器材 · 预约运动活动 · 一起变强</p><p class="small">户外健身活动与共享装备协同调度平台</p></section><section class="auth-content"><div class="eyebrow">YOUR NEXT REP STARTS HERE</div><h2>${authMode==='signup'?'加入 K’s Muscle':authMode==='reset'?'找回密码':'欢迎回来'}</h2><p class="muted">${authMode==='reset'?'教学环境支持一次性重置令牌。':'登录后即可报名活动、预约装备，管理你的户外计划。'}</p><div class="auth-tabs"><button data-auth="login">登录</button><button data-auth="signup">注册</button></div><form id="auth-form">${authMode==='signup'?field('name','你的姓名'):''}${field('account','邮箱 / 手机号')}${authMode!=='reset'?field('password','密码（10–128位）','password'):''}<p id="auth-error" class="form-error" role="alert"></p><button class="primary">${authMode==='signup'?'创建账号':authMode==='reset'?'获取教学重置令牌':'登录并探索'}</button></form><button class="subtle" data-auth="reset">忘记密码</button><div class="demo">本机教学账号（须以 --demo 启动）<br>统一密码：TrailDemo2026!<br><button data-demo="user">普通用户</button><button data-demo="leader">活动领队</button><button data-demo="admin">管理员</button></div></section></div>`;
  document.querySelector('#auth-form').onsubmit=async event=>{
    event.preventDefault(); const b=event.target.querySelector('button');b.disabled=true;
    try {
      const data=Object.fromEntries(new FormData(event.target));
      if(authMode==='reset'){
        const result=await api('reset-request',data);
        requireReset(result);
      } else {await api(authMode,data);if(authMode==='signup'){authMode='login';renderAuth();toast('注册成功，请登录');}else await refresh();}
    } catch(error){document.querySelector('#auth-error').textContent=error.message;}
    finally{b.disabled=false;}
  };
}
function requireReset(result) {
  if(!result.reset_token){toast(result.message);return;}
  dialog('重置密码',`<p class="notice">本机教学验证通道，不代表已发送邮件或短信。</p>${field('password','新密码（10–128位）','password')}`,data=>api('reset',{...data,token:result.reset_token}));
}
function render() {
  const nav=[['activities','⌁','发现活动'],['equipment','♧','健身器材'],['coach','✦','运动助手'],['records','▤','我的行程'],['messages','◇','消息与信用']];
  if(state.user.role==='leader')nav.push(['leader','⚑','领队工作台']);
  if(state.user.role==='admin')nav.push(['admin','▦','管理控制台'],['audit','≡','审计与统计']);
  app.innerHTML=`<div class="shell"><aside>${brand()}<div class="nav-label">TRAIN / SHARE / REPEAT</div><nav>${nav.map(([id,icon,name])=>`<button data-page="${id}" class="${page===id?'active':''}"><span class="icon">${icon}</span>${name}</button>`).join('')}</nav><div class="aside-note">好器材，值得一起用。<br>每一份努力，都在积累力量。<br><br>时间统一显示为北京时间 UTC+8</div><div class="profile"><span class="avatar">${text(state.user.name[0])}</span><div>${userText(state.user.name)}<small>${label(state.user.role)}</small></div><button data-action="logout" title="退出">↗</button></div></aside><main class="main"><header><span class="crumb">K's Muscle &nbsp; / &nbsp; ${nav.find(n=>n[0]===page)?.[2]||''}</span><div class="right"><span class="live">今天，也要比昨天更强一点</span><button data-page="messages">◇ &nbsp; ${state.notifications.filter(n=>!n.read).length}</button></div></header><div id="content"></div><footer class="footer"><span>K's Muscle · 让每一份力量被共享</span><span>线下交接 · 线上协同</span></footer></main></div>`;
  const renderers={activities:activitiesView,equipment:equipmentView,coach:coachView,records:recordsView,messages:messagesView,leader:leaderView,admin:adminView,audit:auditView};
  document.querySelector('#content').innerHTML=(renderers[page]||activitiesView)();
  const searchInput=document.querySelector('#search');
  if(searchInput)searchInput.oninput=event=>{search=event.target.value;const pos=event.target.selectionStart;render();const input=document.querySelector('#search');input.focus();input.setSelectionRange(pos,pos);};
}
function heading(english,title,subtitle,extra=''){return `<div class="page-title"><div><div class="eyebrow">${english}</div><h1>${title}</h1><p class="muted">${subtitle}</p></div>${extra}</div>`;}
let coachResult=null;
function coachView(){
  return heading('YOUR LOCAL FITNESS COACH','今天，怎么练？','选择目标和经验，获取活动、器材与使用指南。')+`<div class="notice">本地推荐助手：使用精选训练知识与系统实际库存，无需 API Key。</div><section class="panel"><div class="form-grid">${select('coach_goal','训练目标',[['strength','基础力量'],['cardio','户外有氧'],['mobility','灵活与核心']])}${select('coach_level','运动经验',[['beginner','刚刚开始'],['regular','规律运动']])}${field('coach_minutes','可用时间（分钟）','number',30)}</div>${button('coach_recommend','','生成我的建议','primary')}</section><div id="coach-result">${coachResult?coachResultView(coachResult):empty('选好目标，开始你的第一份运动计划。')}</div>`;
}
function coachResultView(result){
  return `<section class="panel"><h2>你的训练安排</h2><p class="muted">${text(result.summary)}</p><p>${text(result.focus)}</p><div class="stats">${Object.entries(result.plan).map(([key,value])=>`<div class="stat"><small>${{warmup:'热身',training:'训练',cooldown:'放松'}[key]}</small><p>${text(value)}</p></div>`).join('')}</div><p class="notice warning">${text(result.safety)}</p></section><section class="panel"><h2>推荐器材与使用指南</h2>${result.equipment.map(e=>`<div class="coach-guide"><div class="panel-head"><h3>${userText(e.name)}</h3>${button('reserve',e.id,'预约器材 →')}</div><p class="meta">${text(e.asset)} · ${text(e.title)}</p><p>${text(e.preparation)}</p><ol>${e.steps.map(step=>`<li>${text(step)}</li>`).join('')}</ol><p class="notice">${text(e.caution)}</p></div>`).join('')||empty('当前没有匹配的在役器材，可先进行轻松步行和徒手热身。')}</section><section class="panel"><h2>可以参加的活动</h2>${result.activities.map(a=>`<div class="row"><div><strong>${userText(a.title)}</strong><span>${text(a.difficulty)}</span> · ${date(a.start)}</div>${button('activity',a.id,'活动详情')}</div>`).join('')||empty('当前没有符合条件的开放活动，请稍后查看。')}</section>`;
}
function activityCard(a,index){
  return `<article class="card"><div class="card-art art${index%3}"><span class="art-caption">EXPLORE THE OUTDOORS / 0${index+1}</span></div><div class="card-body"><div>${badge(a.status)} &nbsp; <span class="small muted"><span>${text(a.difficulty)}</span> · ${userText(a.owner_name)}</span></div><h3>${userText(a.title)}</h3><div class="meta">◷ &nbsp; ${date(a.start)} — ${date(a.end)}<br>⌖ &nbsp; ${userText(a.place)}</div><div class="card-footer"><small>${a.enrolled} / ${a.capacity} 人已报名</small>${button('activity',a.id,'查看活动 →')}</div></div></article>`;
}
function activitiesView(){
  const published=state.activities.filter(a=>a.status==='published');
  const list=state.activities.filter(a=>['published','running','ended'].includes(a.status)&&(filter==='全部'||a.difficulty===filter)&&a.title.includes(search));
  return heading('MOVE WITH PURPOSE','你的力量，从这里开始','借用合适的器材，加入运动计划，让每一次训练更有动力。')+`<section class="hero"><div class="hero-copy"><div class="eyebrow">LESS WAITING. MORE TRAINING.</div><h2>器材共享。<br>力量，不设限。</h2><p>不必拥有所有器材，也能开始认真训练。按时预约、线下取用，和伙伴一起把热爱练成日常。</p><button data-page="equipment"><span>探索健身器材</span><span aria-hidden="true"> ↗</span></button></div><div class="strength-art" aria-hidden="true"><div class="orbit"></div><span class="strength-number">01 / STRONGER TOGETHER</span>${muscleArt}<span class="strength-caption">BUILD YOUR<br>OWN STRENGTH.</span></div></section><div class="stats"><div class="stat"><small>正在招募的活动</small><b>${published.length.toString().padStart(2,'0')}</b><small>发现下一段旅程 ↗</small></div><div class="stat"><small>在役共享装备</small><b>${state.equipment.filter(e=>e.status==='active').length.toString().padStart(2,'0')}</b><small>按件预约 · 轻装出行</small></div><div class="stat"><small>我的有效报名</small><b>${state.registrations.filter(r=>r.user_id===state.user.id&&['registered','checked_in'].includes(r.status)).length.toString().padStart(2,'0')}</b><small>把期待写进行程</small></div><div class="stat"><small>我的待取用装备</small><b>${state.reservations.filter(r=>r.user_id===state.user.id&&r.status==='reserved').length.toString().padStart(2,'0')}</b><small>线下交接 · 出发有备</small></div></div><section class="gear-preview"><div class="section-heading"><div><div class="eyebrow">YOUR NEXT SESSION, EQUIPPED</div><h2>器材就位，你来开练</h2></div><button data-page="equipment"><span>查看全部器材</span> ↗</button></div><div class="grid">${state.equipment.filter(e=>e.status==='active').slice(0,3).map(e=>`<article class="card gear-card"><div class="equipment-symbol">${gearArt(e.type)}<span class="asset-tag">${text(e.asset)}</span></div><div class="card-body">${badge(e.status)}<h3>${userText(e.name)}</h3><p class="meta">${userText(e.place)}</p><div class="card-footer"><small>按件预约 · 线下交接</small>${button('reserve',e.id,'预约器材 →')}</div></div></article>`).join('')||empty('暂时没有在役装备')}</div></section><div class="section-heading"><h2>一起动起来</h2><span class="muted small">找到你的节奏，也找到你的伙伴</span></div><div class="filters">${['全部','入门','轻松','进阶'].map(f=>`<button data-filter="${f}" class="${filter===f?'selected':''}">${f}</button>`).join('')}<input id="search" aria-label="搜索活动" placeholder="搜索感兴趣的活动…" value="${text(search)}"></div><div class="grid">${list.map(activityCard).join('')}</div>${!list.length?empty('暂时没有符合条件的活动，换个条件试试。'):''}`;
}
function equipmentView(){
  const list=state.equipment.filter(e=>e.status==='active');
  return heading('THE EQUIPMENT LOCKER','选好器材，开始你的训练','按实物资产预约；以提交时的时段校验结果为准。',button('reserve','','预约装备','primary'))+`<div class="notice">装备采用线下交接，无支付和押金。不同预约可首尾衔接；逾期未还的装备暂停新增预约。</div><div class="grid">${list.map(e=>`<article class="card"><div class="equipment-symbol">${gearArt(e.type)}</div><div class="card-body">${badge(e.status)}<h3>${userText(e.name)}</h3><div class="meta">${userText(e.type)} · ${userText(e.asset)}<br>⌖ ${userText(e.place)}<br>负责人：${userText(e.owner_name)}</div><p class="small muted">${userText(e.description)}</p><div class="card-footer"><small>按实例 · 按时段预约</small>${button('reserve',e.id,'选择时段 →')}</div></div></article>`).join('')}</div>${!list.length?empty('暂时没有在役装备'):''}`;
}
function reservationRow(r,leader=false){
  return `<div class="row"><div><strong>${userText(r.equipment_name)} ${badge(r.status)}</strong><div class="meta">${leader?userText(r.user_name)+' · ':''}预约 #${r.id} · ${r.registration_id?'关联报名 #'+r.registration_id:'独立预约'}<br>${date(r.start)} → ${date(r.end)}${r.risk?'<br><span class="danger">'+text(r.risk)+'</span>':''}${r.note?'<br>'+userText(r.note):''}</div></div><div class="actions">${!leader&&r.status==='reserved'?button('cancel_reservation',r.id,'取消预约'):''}${leader&&r.status==='reserved'?button('borrow',r.id,'确认借出','primary'):''}${leader&&['borrowed','overdue'].includes(r.status)?button('return',r.id,'归还验收','primary'):''}</div></div>`;
}
function recordsView(){
  const registrations=state.registrations.filter(r=>r.user_id===state.user.id);
  const reservations=state.reservations.filter(r=>r.user_id===state.user.id);
  return heading('MY OUTDOOR PLANS','我的行程与装备','报名不自动占用装备；请为你的行程单独完成装备预约。')+`<section class="panel"><h2>活动报名</h2>${registrations.map(r=>`<div class="row"><div><strong>${userText(r.title)} ${badge(r.status)}</strong><span class="meta">报名 #${r.id} · ${date(r.created)}</span></div><div class="actions">${button('activity',r.activity_id,'活动详情')}${r.status==='registered'?button('cancel_registration',r.id,'取消报名'):''}${['registered','checked_in'].includes(r.status)?button('linked_reserve',r.id,'关联装备','primary'):''}</div></div>`).join('')||empty('还没有报名记录，去发现一场活动吧。')}</section><section class="panel"><h2>装备预约与借还</h2>${reservations.map(r=>reservationRow(r)).join('')||empty('还没有装备预约')}</section>`;
}
function messagesView(){
  const restrictions=state.restrictions.filter(r=>r.user_id===state.user.id&&!r.revoked&&new Date(r.end)>new Date());
  return heading('MESSAGES & TRUST','每个进展，都有回音','查看站内通知、违规依据与申诉处理结果。')+restrictions.map(r=>`<div class="notice warning">新增报名与预约受限：${date(r.start)} — ${date(r.end)}。归还、查询和申诉不受影响。</div>`).join('')+`<div class="split"><section class="panel"><h2>站内通知</h2>${state.notifications.map(n=>`<div class="row"><div><p>${text(n.message)}</p><span class="meta">${date(n.created)} · ${n.read?'已读':'未读'}</span></div>${!n.read?button('read_notification',n.id,'已读'):''}</div>`).join('')||empty('暂时没有新消息')}</section><section class="panel"><h2>信用与申诉</h2>${state.violations.filter(v=>v.user_id===state.user.id).map(v=>`<div class="row"><div><strong>${label(v.kind)} ${badge(v.status)}</strong><p class="small">${userText(v.evidence)}</p><div class="meta">发生于 ${date(v.event_time)}</div>${state.appeals.filter(a=>a.violation_id===v.id).map(a=>`<p class="small">申诉：${label(a.status)} ${userText(a.decision||'')}</p>`).join('')}</div>${v.status==='effective'&&!state.appeals.some(a=>a.violation_id===v.id)?button('appeal',v.id,'提交申诉'):''}</div>`).join('')||empty('暂无违规记录，请继续文明参与。')}</section></div>`;
}
function leaderView(){
  const mine=state.activities.filter(a=>a.owner_id===state.user.id);
  return heading('LEADER WORKSPACE','把每一次出发，安排妥当','活动组织、参与者管理与装备交接，集中处理。',button('new_activity','','创建活动','primary'))+`<section class="panel"><h2>我负责的活动</h2>${mine.map(a=>`<div class="row"><div><strong>${userText(a.title)} ${badge(a.status)}</strong><div class="meta">${date(a.start)} · ${a.enrolled}/${a.capacity} 人${a.reason?'<br>处理意见：'+userText(a.reason):''}</div></div><div class="actions">${button('roster',a.id,'名单 / 签到')}${a.status==='draft'?button('edit_activity',a.id,'编辑')+button('submit_activity',a.id,'提交审核','primary'):''}${a.status==='published'&&!a.enrolled?button('unpublish_activity',a.id,'下架修改'):''}${!['ended','cancelled'].includes(a.status)?button('cancel_activity',a.id,'取消 / 中止','danger'):''}${button('copy_activity',a.id,'复制为新草稿')}</div></div>`).join('')||empty('先创建你的第一场活动')}</section><section class="panel"><div class="panel-head"><h2>我管辖的装备</h2>${button('new_equipment','','登记装备')}</div>${state.equipment.filter(e=>e.owner_id===state.user.id).map(e=>`<div class="row"><div><strong>${userText(e.name)} ${badge(e.status)}</strong><span class="meta">${userText(e.asset)} · ${userText(e.place)}${e.reason?' · '+userText(e.reason):''}</span></div><div class="actions">${e.status==='pending'?button('edit_equipment',e.id,'修改重提'):e.status!=='retired'?button('equipment_state',e.id,'更新状态'):''}</div></div>`).join('')||empty('暂无管辖装备')}</section><section class="panel"><h2>装备交接队列</h2>${state.reservations.filter(r=>r.owner_id===state.user.id).map(r=>reservationRow(r,true)).join('')||empty('暂无交接记录')}</section>`;
}
function adminView(){
  return heading('OPERATIONS CONSOLE','有序协同，安心出发','审核发布内容，处理违规申诉，管理人员与责任移交。')+`<section class="panel"><h2>待审核活动</h2>${state.activities.filter(a=>a.status==='pending').map(a=>`<div class="row"><div><strong>${userText(a.title)}</strong><span class="meta">${userText(a.owner_name)} · ${date(a.start)}</span></div><div class="actions">${button('activity',a.id,'完整详情')}${button('review_activity',a.id,'审核','primary')}</div></div>`).join('')||empty('当前没有待审核活动')}</section><section class="panel"><h2>待审核装备</h2>${state.equipment.filter(e=>e.status==='pending').map(e=>`<div class="row"><div><strong>${userText(e.name)} · ${userText(e.asset)}</strong><p class="meta">${userText(e.description)}<br>${userText(e.place)} · ${date(e.available_from)} → ${date(e.available_to)}<br>负责人：${userText(e.owner_name)}</p></div>${button('review_equipment',e.id,'审核','primary')}</div>`).join('')||empty('当前没有待审核装备')}</section><div class="split"><section class="panel"><h2>违规核定</h2>${state.violations.filter(v=>v.status==='pending').map(v=>`<div class="row"><div><strong>#${v.id} ${label(v.kind)} · 用户 #${v.user_id}</strong><p class="small">${userText(v.evidence)}</p></div>${button('review_violation',v.id,'核定')}</div>`).join('')||empty('没有待核定违规')}</section><section class="panel"><h2>申诉处理</h2>${state.appeals.filter(a=>a.status==='pending').map(a=>`<div class="row"><div><strong>申诉 #${a.id} · 违规 #${a.violation_id}</strong><p class="small">${userText(a.reason)}</p></div>${button('review_appeal',a.id,'裁定')}</div>`).join('')||empty('没有待处理申诉')}</section></div><section class="panel"><h2>人员与权限</h2>${state.users.map(u=>`<div class="row"><div><strong>${userText(u.name)}</strong><span class="meta">用户 #${u.id} · ${label(u.role)} · ${u.active?'启用':'停用'}</span></div>${u.role!=='admin'?button('manage_user',u.id,'管理权限'):''}</div>`).join('')}</section><section class="panel"><h2>调度异常与责任管理</h2><div class="actions">${button('transfer','','移交活动 / 装备责任')}</div>${state.activities.filter(a=>['published','running'].includes(a.status)).map(a=>`<div class="row"><span>${userText(a.title)}</span>${button('cancel_activity',a.id,'取消 / 中止活动')}</div>`).join('')}${state.reservations.filter(r=>r.risk&&r.status==='reserved').map(r=>`<div class="row"><div>预约 #${r.id} · ${userText(r.equipment_name)}<p class="danger small">${text(r.risk)}</p></div>${button('cancel_reservation',r.id,'取消异常预约')}</div>`).join('')}</section>`;
}
function auditView(){return heading('TRACEABLE OPERATIONS','审计与业务统计','按事件发生时间核对业务；周为周一至周日，月为自然月。')+`<section class="panel"><div class="actions">${button('weekly','','查看本周统计','primary')}${button('monthly','','查看本月统计')}${button('audit_query','','查询操作审计')}</div><div id="report"><p class="muted">请选择统计周期，或按操作人、对象和时间查询审计。</p></div></section>`;}

function showActivity(id){
  const a=state.activities.find(a=>a.id===id);
  const registration=state.registrations.find(r=>r.activity_id===id&&r.user_id===state.user.id&&r.status!=='cancelled');
  dialog(a.title,`${badge(a.status)}<dl class="detail-list"><dt>活动说明</dt><dd>${userText(a.description)}</dd><dt>路线</dt><dd>${userText(a.route)}</dd><dt>集合地点</dt><dd>${userText(a.place)}</dd><dt>时间（北京时间）</dt><dd>${date(a.start)} → ${date(a.end)}</dd><dt>报名截止</dt><dd>${date(a.deadline)}</dd><dt>难度 / 名额 / 负责人</dt><dd><span>${text(a.difficulty)}</span> · ${a.enrolled}/${a.capacity} · ${userText(a.owner_name)}</dd><dt>安全须知</dt><dd>${userText(a.safety)}</dd></dl><p class="notice warning">普通取消须距开始至少24小时；不足24小时请联系活动领队办理例外。报名成功后仍须单独预约装备。</p>${registration?'<p>你已报名，前往“我的行程”预约关联装备。</p>':''}`,a.status==='published'&&!registration?()=>command('register',{id}):null,'确认报名');
}
function editActivity(id,copy=false){
  const a=state.activities.find(a=>a.id===id)||{};
  const start=a.start||new Date(Date.now()+3*86400000).toISOString();
  const end=a.end||new Date(Date.now()+3*86400000+5*3600000).toISOString();
  dialog(copy?'复制为新活动草稿':id?'编辑活动草稿':'创建活动草稿',field('title','活动标题','text',a.title)+area('description','活动说明',a.description)+area('route','路线',a.route)+field('place','集合地点','text',a.place)+`<div class="form-grid">${field('start','开始时间 · 北京时间','datetime-local',local(start))}${field('end','结束时间 · 北京时间','datetime-local',local(end))}${field('deadline','报名截止 · 北京时间','datetime-local',local(a.deadline||start))}${field('capacity','人数上限','number',a.capacity||12)}</div>`+select('difficulty','难度',[['入门','入门'],['轻松','轻松'],['进阶','进阶']],a.difficulty)+area('safety','安全提示',a.safety),data=>command('save_activity',{...data,id:copy?undefined:id,capacity:Number(data.capacity),start:zoned(data.start),end:zoned(data.end),deadline:zoned(data.deadline)}),'保存草稿');
}
function editEquipment(id){
  const e=state.equipment.find(e=>e.id===id)||{};
  dialog(id?'修改装备并重新待审':'登记装备',field('asset','唯一资产编号','text',e.asset)+field('name','装备名称','text',e.name)+field('type','装备类型','text',e.type)+area('description','描述',e.description)+field('place','交接地点','text',e.place)+field('available_from','可服务开始 · 北京时间','datetime-local',local(e.available_from||new Date()))+field('available_to','可服务结束 · 北京时间','datetime-local',local(e.available_to||new Date(Date.now()+365*86400000))),data=>command('save_equipment',{...data,id,available_from:zoned(data.available_from),available_to:zoned(data.available_to)}));
}
function reserve(equipmentId,registrationId){
  const operationId=crypto.randomUUID();
  const r=state.registrations.find(r=>r.id===registrationId);
  const a=r?state.activities.find(a=>a.id===r.activity_id):null;
  const start=a?.start||new Date(Date.now()+3600000).toISOString(),end=a?new Date(Math.ceil(new Date(a.end).getTime()/60000)*60000).toISOString():new Date(Date.now()+5*3600000).toISOString();
  dialog(a?'为活动预约装备':'预约共享装备',`${a?'<div class="notice">关联活动：'+userText(a.title)+'。时间须覆盖整个活动。</div>':''}${field('start','取用时间 · 北京时间','datetime-local',local(start))}${field('end','应还时间 · 北京时间','datetime-local',local(end))}<p class="small muted">可多选；任一装备冲突时全部失败，不产生部分占用。</p>${state.equipment.filter(e=>e.status==='active').map(e=>`<label class="check-row"><input type="checkbox" name="equipment" value="${e.id}" ${equipmentId===e.id?'checked':''}><span>${userText(e.name)} · ${userText(e.asset)}</span></label>`).join('')}`,data=>command('reserve',{operation_id:operationId,start:zoned(data.start),end:zoned(data.end),registration_id:registrationId,equipment_ids:[...document.querySelectorAll('[name=equipment]:checked')].map(el=>Number(el.value))}));
}
function roster(id){
  const a=state.activities.find(a=>a.id===id),rows=state.registrations.filter(r=>r.activity_id===id);
  const reservations=state.reservations.filter(r=>rows.some(reg=>reg.id===r.registration_id));
  dialog('参与名单 · '+a.title,`<a href="/api/roster?id=${id}" download="roster-${id}.csv">导出脱敏名单 CSV ↗</a>${rows.map(r=>`<div class="row"><div><strong>${userText(r.user_name)} ${badge(r.status)}</strong><span class="meta">报名 #${r.id}</span></div><div class="actions">${r.status==='registered'?button('checkin',r.id,'登记签到')+button('cancel_registration',r.id,'例外取消'):''}${r.status==='checked_in'?button('checkin',r.id,'更正签到')+button('complete_registration',r.id,'确认完成'):''}${r.status==='registered'&&a.status==='ended'?button('report_absence',r.id,'提交缺席证据'):''}</div></div>`).join('')||empty('暂无报名')}<h3>关联装备准备情况</h3>${reservations.map(r=>`<p class="small">${userText(r.user_name)} · ${userText(r.equipment_name)} · ${label(r.status)} ${text(r.risk||'')}</p>`).join('')||'<p class="muted">暂无关联装备预约</p>'}`,null);
}
async function handle(action,id){
  if(action==='coach_recommend'){
    const container=document.querySelector('#coach-result');
    try{
      coachResult=await api('coach',{goal:document.querySelector('[name=coach_goal]').value,level:document.querySelector('[name=coach_level]').value,minutes:Number(document.querySelector('[name=coach_minutes]').value),language:I18n.language});
      container.innerHTML=coachResultView(coachResult);
    }catch(error){toast(error.message);}
    return;
  }
  if(action==='logout'){await api('logout',{});state=null;page='activities';filter='全部';search='';renderAuth();return;}
  if(action==='activity')return showActivity(id);
  if(action==='new_activity'||action==='edit_activity'||action==='copy_activity')return editActivity(id,action==='copy_activity');
  if(action==='new_equipment'||action==='edit_equipment')return editEquipment(id);
  if(action==='reserve')return reserve(id);
  if(action==='linked_reserve')return reserve(undefined,id);
  if(action==='roster')return roster(id);
  if(modal.open)modal.close();
  if(['review_activity','review_equipment','review_violation','review_appeal'].includes(action)){
    return dialog('审核与处理',select('decision','处理结果',[['yes','批准 / 支持 / 生效'],['no','驳回 / 撤销']])+area('reason','处理理由')+(action==='review_appeal'?field('password','重新验证管理员密码','password'):''),data=>command(action,{...data,id,approve:data.decision==='yes'}));
  }
  if(['cancel_activity','cancel_registration','checkin','appeal'].includes(action))return dialog({cancel_activity:'取消 / 中止活动',cancel_registration:'取消报名',checkin:'签到记录',appeal:'提交申诉'}[action],area('reason',action==='cancel_registration'?'取消理由（不足24小时须由活动领队办理）':'操作说明 / 理由'),data=>command(action,{id,...data}));
  if(action==='report_absence')return dialog('提交缺席证据',area('evidence','证据说明（由管理员核定后生效）'),data=>command(action,{id,...data}));
  if(action==='borrow')return dialog('线下交接 · 确认借出',area('note','借用人、实物核验与出借状态'),data=>command(action,{id,...data}));
  if(action==='return')return dialog('归还验收',select('condition','实物完好情况',[['good','完好'],['damaged','损坏（转维修并提交核定）']])+area('note','验收说明 / 损坏证据'),data=>command(action,{id,...data}));
  if(action==='equipment_state')return dialog('更新装备状态',select('status','装备状态',[['active','在役'],['maintenance','维修'],['retired','停用']])+area('reason','状态说明'),data=>command(action,{id,...data}));
  if(action==='manage_user'){
    const u=state.users.find(u=>u.id===id);
    return dialog('管理用户 · '+u.name,select('role','角色',[['user','普通用户'],['leader','活动领队']],u.role)+select('active','账号状态',[[1,'启用'],[0,'停用']],u.active)+field('password','重新验证管理员密码','password'),data=>command(action,{id,...data,active:Number(data.active)}));
  }
  if(action==='transfer')return dialog('责任移交',select('type','对象类型',[['activities','活动'],['equipment','装备']])+field('id','对象 ID','number')+select('owner_id','新领队',state.users.filter(u=>u.role==='leader'&&u.active).map(u=>[u.id,u.name]))+field('password','重新验证管理员密码','password'),data=>command(action,{...data,id:Number(data.id),owner_id:Number(data.owner_id)}));
  if(action==='weekly'||action==='monthly'){
    const beijing=new Date(Date.now()+8*3600000);let start=new Date(beijing),end;
    start.setUTCHours(0,0,0,0);
    if(action==='weekly'){start.setUTCDate(start.getUTCDate()-(start.getUTCDay()+6)%7);end=new Date(start.getTime()+7*86400000);}
    else{start.setUTCDate(1);end=new Date(start);end.setUTCMonth(end.getUTCMonth()+1);}
    const from=new Date(start.getTime()-8*3600000).toISOString(),to=new Date(end.getTime()-8*3600000).toISOString();
    const stats=await api('statistics?'+new URLSearchParams({start:from,end:to}));
    document.querySelector('#report').innerHTML=`<p class="meta">北京时间 ${date(from)} 至 ${date(to)}（不含终点）</p><div class="stats">${Object.entries(stats).map(([name,count])=>`<div class="stat"><small>${name}</small><b>${count}</b></div>`).join('')}</div><p class="small muted">发布按首次发布时间；报名按成功记录（含后来取消）；借还按完成时间；违规按发生时间且当前生效。</p>`;return;
  }
  if(action==='audit_query')return dialog('查询审计',field('actor_id','操作人 ID（可选）','number','',false)+select('type','对象类型',[['','全部'],['activities','活动'],['equipment','装备'],['reservations','预约'],['registrations','报名'],['review_violation','违规核定'],['review_appeal','申诉裁定']])+field('id','对象 ID（可选）','number','',false)+field('start','起始时间（可选，北京时间）','datetime-local','',false)+field('end','结束时间（可选，北京时间）','datetime-local','',false),async data=>{
    const rows=await api('audit?'+new URLSearchParams({...data,start:zoned(data.start),end:zoned(data.end)}));
    return {afterRefresh(){document.querySelector('#report').innerHTML=`<p class="meta">最多显示最近500条匹配记录</p><div class="table-wrap"><table><thead><tr><th>时间</th><th>操作人</th><th>动作</th><th>对象</th><th>摘要</th><th>请求编号</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${date(r.created)}</td><td>#${r.actor_id} ${label(r.role)}</td><td>${text(r.action)}</td><td>${text(r.object_type)} #${r.object_id}</td><td>${userText(r.summary)}</td><td>${text(r.request_id)}</td></tr>`).join('')}</tbody></table></div>`;}};
  });
  await command(action,{id});await refresh();toast('操作成功');
}
document.addEventListener('click',async event=>{
  const target=event.target.closest('button') || event.target.closest('.card')?.querySelector('[data-action]');if(!target || target.disabled)return;
  if(target.hasAttribute('data-language') && page==='coach' && coachResult){await handle('coach_recommend');return;}
  if(target.dataset.auth){authMode=target.dataset.auth;renderAuth();return;}
  if(target.dataset.demo){document.querySelector('[name=account]').value=target.dataset.demo+'@example.test';const password=document.querySelector('[name=password]');if(password)password.value='TrailDemo2026!';return;}
  if(target.dataset.page){if(page===target.dataset.page)return;await transitionContent(()=>{page=target.dataset.page;filter='全部';search='';render();});return;}
  if(target.dataset.filter){if(filter===target.dataset.filter)return;await transitionContent(()=>{filter=target.dataset.filter;render();},true);return;}
  if(target.dataset.action){target.disabled=true;try{await handle(target.dataset.action,Number(target.dataset.id)||undefined);}catch(error){toast(error.message);}finally{target.disabled=false;}}
});
refresh();
