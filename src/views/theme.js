'use strict';
// Apply before the stylesheet paints; switching never rebuilds forms or business state.
window.Theme = (() => {
  let mode='dark';
  try { mode=localStorage.getItem('km-theme')==='light'?'light':'dark'; } catch {}
  document.documentElement.dataset.theme=mode;
  const sun='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg>';
  const moon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A9 9 0 0 1 9.5 3.5a9 9 0 1 0 11 11Z"/></svg>';
  function mount(){
    for(const host of document.querySelectorAll('.topbar-tools,.auth-tabs,.dialog-head')){
      let button=host.querySelector('[data-theme-toggle]');
      if(!button){button=document.createElement('button');button.type='button';button.dataset.themeToggle='';button.className='theme-toggle';host.prepend(button);}
      const english=document.documentElement.lang==='en';
      const label=mode==='dark'?(english?'Switch to light mode':'切换至明亮模式'):(english?'Switch to dark mode':'切换至黑夜模式');
      if(button.dataset.mode!==mode){button.innerHTML=mode==='dark'?sun:moon;button.dataset.mode=mode;}
      button.setAttribute('aria-label',label);button.setAttribute('title',label);
    }
  }
  document.addEventListener('click',event=>{
    if(!event.target.closest('[data-theme-toggle]'))return;
    mode=mode==='dark'?'light':'dark';document.documentElement.dataset.theme=mode;
    try { localStorage.setItem('km-theme',mode); } catch {}
    mount();
  });
  window.addEventListener('storage',event=>{
    if(event.key!=='km-theme')return;
    mode=event.newValue==='light'?'light':'dark';document.documentElement.dataset.theme=mode;mount();
  });
  return {mount,get mode(){return mode;}};
})();
