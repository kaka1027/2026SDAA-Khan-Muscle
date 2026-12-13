'use strict';

window.TripMap = (() => {
  const venues = new Map([
    ['白云山风景区公交站', [113.2901258, 23.1587116]],
    ['广州自行车轮滑极限运动中心', [113.3917956, 23.0534493]],
    ['火炉山森林公园南门停车场', [113.3776017, 23.1784195]]
  ]);
  const colors = {
    dark: ['#19251d', '#284331', '#273e42', '#37545a', '#354338', '#696e53'],
    light: ['#e8ecdf', '#c4d8b7', '#b4d0d4', '#9bbdc1', '#d0d5c7', '#fffdf2']
  };
  const layers = [
    {id:'land', type:'background', property:'background-color'},
    {id:'green', type:'fill', property:'fill-color'},
    {id:'water', type:'fill', property:'fill-color'},
    {id:'stream', type:'line', property:'line-color', width:1.2},
    {id:'street', type:'line', property:'line-color', width:['interpolate',['linear'],['zoom'],11,.3,15,1]},
    {id:'arterial', type:'line', property:'line-color', width:['interpolate',['linear'],['zoom'],11,.6,15,2.6]}
  ];
  let library;

  function loadLibrary() {
    if (!library) {
      library = new Promise((resolve,reject)=>{
        const script = document.createElement('script');
        script.src = '/vendor/maplibre-gl-csp.js';
        script.onload = ()=>resolve(window.maplibregl);
        script.onerror = ()=>{
          library = undefined;
          script.remove();
          reject(new Error('MapLibre failed to load'));
        };
        document.head.append(script);
      });
    }
    return library;
  }

  function palette() {
    return colors[document.documentElement.dataset.theme==='light'?'light':'dark'];
  }

  function createStyle() {
    const theme = palette();
    return {
      version:8,
      sources:{guangzhou:{type:'geojson',data:'/media/guangzhou-map.geojson'}},
      layers:layers.map(({id,type,property,width},index)=>({
        id,type,
        ...(type==='background'?{}:{source:'guangzhou',filter:['==',['get','kind'],id]}),
        paint:{[property]:theme[index],...(width?{'line-width':width}:{})}
      }))
    };
  }

  function mount(panel, reducedMotion) {
    const viewport = panel.querySelector('.trip-map-viewport');
    const controls = panel.querySelector('.trip-map-controls');
    const caption = panel.querySelector('.trip-map-caption');
    const captionPlace = caption.querySelector('strong');
    const attribution = panel.querySelector('.trip-map-attribution');
    const status = panel.querySelector('.trip-map-status');
    viewport.inert = true;
    let map, marker, current, destination;
    let loading, failed, disposed, ready;
    const themeObserver = new MutationObserver(()=>{
      if (!ready) return;
      const theme = palette();
      layers.forEach(({id,property},index)=>map.setPaintProperty(id,property,theme[index]));
    });
    themeObserver.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
    const zoom = event=>{
      const button = event.target.closest('[data-trip-zoom]');
      if (!button || !ready || !destination) return;
      map.zoomTo(map.getZoom()+Number(button.dataset.tripZoom),{duration:reducedMotion.matches?0:280});
    };
    controls.addEventListener('click',zoom);
    const stopMotion = ()=>{
      if (reducedMotion.matches && ready && destination) map.stop().jumpTo(destinationCamera());
    };
    reducedMotion.addEventListener('change',stopMotion);

    function destinationCamera() {
      return {center:destination,zoom:14.45,pitch:0,bearing:0};
    }

    function updateStatus() {
      viewport.classList.toggle('is-visible',Boolean(destination && ready && !failed));
      viewport.inert = !viewport.classList.contains('is-visible');
      caption.hidden = controls.hidden = attribution.hidden = !viewport.classList.contains('is-visible');
      status.hidden = viewport.classList.contains('is-visible');
      status.textContent = !destination ? '地图位置待确认' : failed ? '地图暂不可用，请按文字地址集合。' : '正在加载集合点地图…';
    }

    async function show(place) {
      destination = venues.get(place?.trim());
      captionPlace.textContent = place || '';
      updateStatus();
      if (!destination) {
        map?.stop();
        return;
      }
      if (ready) {
        marker.setLngLat(destination);
        if (current!==destination) {
          map.stop();
          map.resize();
          if (reducedMotion.matches) map.jumpTo(destinationCamera());
          else map.flyTo({...destinationCamera(),duration:1250,curve:1.25});
          current = destination;
        }
        return;
      }
      if (loading || failed) return;
      loading = true;
      try {
        const maplibre = await loadLibrary();
        if (disposed) return;
        maplibre.setWorkerUrl('/vendor/maplibre-gl-csp-worker.js');
        const start = destination || venues.values().next().value;
        map = new maplibre.Map({
          container:viewport,style:createStyle(),center:start,zoom:14.45,
          minZoom:11,maxZoom:16.4,maxPitch:45,
          maxBounds:[[113.17,22.95],[113.52,23.30]],
          renderWorldCopies:false,attributionControl:false,scrollZoom:false,
          fadeDuration:0,canvasContextAttributes:{preserveDrawingBuffer:false}
        });
        map.on('error',()=>{
          if (ready || disposed) return;
          failed = true;
          updateStatus();
        });
        map.once('load',()=>{
          if (disposed) return;
          failed = false;
          ready = true;
          const theme = palette();
          layers.forEach(({id,property},index)=>map.setPaintProperty(id,property,theme[index]));
          const pin = document.createElement('span');
          pin.className = 'trip-map-pin';
          pin.setAttribute('aria-hidden','true');
          marker = new maplibre.Marker({element:pin}).setLngLat(destination || start).addTo(map);
          current = destination;
          if (destination) map.jumpTo(destinationCamera());
          updateStatus();
        });
      } catch {
        failed = true;
        updateStatus();
      }
    }

    return {
      show,
      remove() {
        disposed = true;
        themeObserver.disconnect();
        controls.removeEventListener('click',zoom);
        reducedMotion.removeEventListener('change',stopMotion);
        map?.remove();
      }
    };
  }

  return {mount};
})();
