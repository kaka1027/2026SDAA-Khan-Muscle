'use strict';

window.KhanAvatar = (() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const greeted = new Set();
  let cleanup;
  let current;

  function mount(avatar) {
    cleanup?.();
    if (!avatar) return;

    const poster = avatar.querySelector('.khan-poster');
    const placement = avatar.closest('.khan-shortcut') ? 'home' : 'guide';
    const lifecycle = new AbortController();
    const {signal} = lifecycle;
    let viewer;
    let opening = false;
    let inView = false;
    let pendingGreeting = !greeted.has(placement);

    function usePoster() {
      viewer?.remove();
      viewer = undefined;
      poster.hidden = false;
    }

    function playWhenReady() {
      if (!pendingGreeting || !inView || !viewer?.loaded) return;
      pendingGreeting = false;
      greeted.add(placement);
      viewer.animationName = 'Wave';
      viewer.currentTime = 0;
      viewer.play({repetitions:1});
    }

    async function load() {
      if (opening || viewer || !pendingGreeting || reducedMotion.matches) return;
      opening = true;
      try {
        await import('/vendor/model-viewer.min.js');
        if (signal.aborted || !avatar.isConnected || !inView || reducedMotion.matches) return;
        viewer = document.createElement('model-viewer');
        viewer.setAttribute('aria-hidden', 'true');
        viewer.setAttribute('interaction-prompt', 'none');
        viewer.setAttribute('loading', 'eager');
        viewer.setAttribute('animation-name', 'Wave');
        viewer.setAttribute('animation-crossfade-duration', '0');
        viewer.setAttribute('camera-orbit', '-5deg 84deg 6.3m');
        viewer.setAttribute('camera-target', '-0.13m 1.39m 0m');
        viewer.setAttribute('max-camera-orbit', 'auto auto 8m');
        viewer.setAttribute('field-of-view', '43deg');
        viewer.setAttribute('tone-mapping', 'neutral');
        viewer.setAttribute('exposure', '0.95');
        const progressBar = document.createElement('span');
        progressBar.slot = 'progress-bar';
        progressBar.hidden = true;
        viewer.append(progressBar);
        viewer.addEventListener('poster-dismissed', () => {
          poster.hidden = true;
        }, {once:true, signal});
        viewer.addEventListener('error', usePoster, {once:true, signal});
        viewer.addEventListener('load', () => {
          if (!['Wave','Stand'].every(name=>viewer.availableAnimations.includes(name))) {
            usePoster();
            return;
          }
          playWhenReady();
        }, {once:true, signal});
        viewer.addEventListener('finished', () => {
          viewer.animationName = 'Stand';
          viewer.pause();
        }, {signal});
        viewer.src = '/media/khan.glb';
        avatar.append(viewer);
      } catch {
        usePoster();
      } finally {
        opening = false;
      }
    }

    const observer = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting && entry.intersectionRatio >= .5;
      if (!inView) return;
      if (viewer?.loaded) playWhenReady();
      else load();
    }, {threshold:.5});
    observer.observe(avatar);
    reducedMotion.addEventListener('change', () => {
      if (reducedMotion.matches) usePoster();
      else if (inView) load();
    }, {signal});

    if (placement==='guide') current = () => {
      if (reducedMotion.matches) return;
      pendingGreeting = true;
      if (inView) {
        if (viewer?.loaded) playWhenReady();
        else load();
      }
    };
    cleanup = () => {
      observer.disconnect();
      lifecycle.abort();
      usePoster();
      current = undefined;
      cleanup = undefined;
    };
  }

  return {mount, greet:()=>current?.()};
})();
