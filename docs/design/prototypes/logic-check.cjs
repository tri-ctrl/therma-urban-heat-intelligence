// DOM and state checks only. This is not browser, WebGL or visual acceptance.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {JSDOM}=require('../../../apps/web/node_modules/jsdom');
const {pathToFileURL}=require('node:url');
const dom=new JSDOM('<!doctype html><html data-mode="studio"><body><div id="app"></div></body></html>',{url:'http://127.0.0.1:8765/concept-b/'});
for(const key of ['window','document','localStorage','navigator','HTMLElement'])Object.defineProperty(globalThis,key,{value:dom.window[key],configurable:true});
globalThis.innerWidth=1440;globalThis.innerHeight=1000;globalThis.requestAnimationFrame=fn=>setTimeout(fn,0);globalThis.getComputedStyle=dom.window.getComputedStyle;
const maps=[];
class MapDouble{
 constructor(options){this.options=options;this.sources={};this.layers=structuredClone(options.style.layers);this.events={};this.zoom=options.zoom;this.pitch=options.pitch||0;this.bearing=options.bearing||0;this.center=Array.isArray(options.center)?options.center:[options.center.lng,options.center.lat];this.canvas=document.createElement('canvas');this.doubleClickZoom={enable(){},disable(){}};maps.push(this);setTimeout(()=>this.events.load?.(),5);}
 on(type,cb){this.events[type]=cb;return this;}off(){}addControl(){}isStyleLoaded(){return true;}
 addSource(id,source){this.sources[id]={_data:source.data,setData(d){this._data=d;}};}getSource(id){return this.sources[id];}
 addLayer(layer){this.layers.push(layer);}getLayer(id){return this.layers.find(l=>l.id===id);}
 setLayerZoomRange(id,min,max){this.getLayer(id).minzoom=min;this.getLayer(id).maxzoom=max;}
 setPaintProperty(id,key,value){this.getLayer(id).paint[key]=value;}getPaintProperty(id,key){return this.getLayer(id).paint[key];}
 setLayoutProperty(id,key,value){this.getLayer(id).layout[key]=value;}getLayoutProperty(id,key){return this.getLayer(id).layout[key];}
 setFilter(id,filter){if(filter)this.getLayer(id).filter=filter;else delete this.getLayer(id).filter;}
 moveLayer(id){const i=this.layers.findIndex(l=>l.id===id);this.layers.push(...this.layers.splice(i,1));}
 getCanvas(){return this.canvas;}getContainer(){return {clientWidth:780};}resize(){}remove(){}
 getCenter(){const c=this.center;return{lng:c[0],lat:c[1],toArray:()=>[...c]};}getZoom(){return this.zoom;}getPitch(){return this.pitch;}getBearing(){return this.bearing;}
 jumpTo(o){if(o.center)this.center=Array.isArray(o.center)?o.center:[o.center.lng,o.center.lat];if(o.zoom!==undefined)this.zoom=o.zoom;if(o.pitch!==undefined)this.pitch=o.pitch;if(o.bearing!==undefined)this.bearing=o.bearing;this.events.move?.();}flyTo(o){this.jumpTo(o);}easeTo(o){this.jumpTo(o);}fitBounds(e){this.center=[(e[0][0]+e[1][0])/2,(e[0][1]+e[1][1])/2];}zoomIn(){this.zoom++;}zoomOut(){this.zoom--;}
 getStyle(){return{version:8,sources:Object.fromEntries(Object.entries(this.sources).map(([id,s])=>[id,{type:'geojson',data:s._data}])),layers:this.layers};}
}
class MarkerDouble{constructor(o){this.el=o.element;}setLngLat(p){this.p=p;return this;}addTo(){return this;}getElement(){return this.el;}remove(){}on(){}getLngLat(){return{lng:this.p[0],lat:this.p[1]};}}
globalThis.maplibregl={Map:MapDouble,Marker:MarkerDouble,ScaleControl:class{},AttributionControl:class{}};
const results=[];const check=(name,fn)=>{fn();results.push({name,result:'PASS'});console.log('PASS '+name);};
const click=a=>{const el=document.querySelector(`[data-action="${a}"]`);assert(el,`Missing action ${a}`);el.click();};
(async()=>{
 const fixtures=await import(pathToFileURL(path.join(__dirname,'shared/fixtures.js')));
 const spatial=await import(pathToFileURL(path.join(__dirname,'shared/spatial.js')));
 await import(pathToFileURL(path.join(__dirname,'shared/workspace.js')));
 await new Promise(r=>setTimeout(r,30));
 const api=window.thermaPrototype;
 check('Workspace initializes and mounts all declared available layers',()=>{assert.equal(window.__THERMA_READY__,true);for(const layer of fixtures.registry.filter(l=>l.available))assert(api.map.getLayer(layer.id),layer.id);});
 check('Fixture IDs are unique, deterministic and explicitly synthetic',()=>{const ids=fixtures.allFeatures.map(f=>f.id);assert.equal(new Set(ids).size,ids.length);assert(fixtures.allFeatures.every(f=>f.properties.classification==='SYNTHETIC'));assert(fixtures.cells.some(f=>f.properties.value===null&&f.properties.nullReason));assert(fixtures.buildings.every(f=>f.properties.height===null));});
 check('Local metric geometry returns known distance and area',()=>{assert(Math.abs(spatial.distance(fixtures.xy(0,0),fixtures.xy(400,0))-400)<.00001);assert(Math.abs(spatial.area(fixtures.rect(0,0,400,300))-120000)<.01);});
 check('All fixture polygons are closed and finite',()=>{for(const f of [...fixtures.allFeatures,...fixtures.land.features]){assert(spatial.coordinates(f.geometry).flat().every(Number.isFinite));if(f.geometry.type==='Polygon')assert.deepEqual(f.geometry.coordinates[0][0],f.geometry.coordinates[0].at(-1));}});
 check('Buffers expand geometry and change intersecting feature context',()=>{const h=fixtures.hotspots[0].geometry;assert(spatial.area(spatial.buffer(h,500))>spatial.area(h));const direct=fixtures.buildings.filter(f=>spatial.intersects(f.geometry,h)).length,expanded=fixtures.buildings.filter(f=>spatial.intersects(f.geometry,spatial.buffer(h,500))).length;assert(expanded>direct);});
 check('All inspector variants render the proper type and source details',()=>{for(const kind of ['cell','hotspot','building','road','school','hospital','park','bus']){const f=fixtures.allFeatures.find(f=>f.properties.kind===kind);api.selectFeature(f.id,false);assert.equal(document.querySelector('#right-heading').textContent,fixtures.categories[kind]);assert(document.querySelector('#inspector-content').textContent.includes('SYNTHETIC'));assert(document.querySelector('#inspector-content').textContent.includes('Expert Details'));}});
 check('Mode switch preserves geographic state and map instance',()=>{api.selectFeature('hotspot-1',false);const before=JSON.stringify(api.state);const sameMap=api.map;click('mode-twin');assert.equal(api.state.mode,'twin');const expected=JSON.parse(before);expected.mode='twin';assert.deepEqual(api.state,expected);assert.equal(api.map,sameMap);click('mode-studio');});
 check('Observation and opacity controls update actual source and style properties',()=>{const f=()=>api.map.getSource('cell-data')._data.features.find(f=>f.properties.value!==null).properties.displayValue;const old=f();document.querySelector('.timeline [data-observation="3"]').click();assert.notEqual(f(),old);assert.equal(api.state.vegetation,1);document.querySelector('[data-layer-details="lst"]').click();const input=document.querySelector('[data-opacity="lst"]');input.value='45';input.dispatchEvent(new window.Event('input',{bubbles:true}));assert.equal(api.map.getPaintProperty('lst','fill-opacity'),.45);});
 check('Proposal creation, version save, reopen and comparison keep immutable geometry',()=>{click('tab-planning');click('draw-proposal');for(const p of [[-300,-100],[100,-100],[100,200]]){const ll=fixtures.xy(...p);api.map.events.click({lngLat:{lng:ll[0],lat:ll[1]}});}click('finish-tool');assert.equal(api.state.proposal.properties.kind,'proposal');click('save-proposal');assert.equal(api.state.saved.length,1);const original=JSON.stringify(api.state.saved[0].geometry);assert.equal(JSON.parse(localStorage.getItem('therma:design:proposals:v1')).length,1);api.state.proposal.geometry=fixtures.rect(0,0,300,300);click('save-proposal');assert.equal(JSON.stringify(api.state.saved[0].geometry),original);document.querySelectorAll('[data-compare-proposal]')[1].click();assert(document.querySelector('#inspector-content').textContent.includes('Footprint version comparison'));document.querySelectorAll('[data-open-proposal]')[1].click();assert.equal(JSON.stringify(api.state.proposal.geometry),original);});
 check('Unavailable analyses retain explicit prerequisite reasons',()=>{click('tab-layers');for(const id of ['population','shadow','impact']){assert(document.querySelector(`[data-visible="${id}"]`).disabled);document.querySelector(`[data-layer-details="${id}"]`).click();assert(document.querySelector(`#details-${id}`).textContent.includes('UNAVAILABLE'));}});
 check('Building heights, shadow, population and impact are never fabricated',()=>{assert(fixtures.buildings.every(f=>f.properties.height===null));assert(fixtures.registry.filter(f=>['shadow','population','impact'].includes(f.id)).every(f=>!f.available&&f.reason));assert.equal(fixtures.cells.find(f=>f.properties.value===null).properties.value,null);});
 // MapLibre's installed style-spec validator checks the complete generated style.
 const spec=require('../../../apps/web/node_modules/@maplibre/maplibre-gl-style-spec');
 check('Generated local MapLibre style passes installed style-spec validation',()=>{const errors=spec.validateStyleMin(api.map.getStyle());assert.deepEqual(errors.map(e=>e.message),[]);});
 const report={timestamp:new Date().toISOString(),type:'DOM/state/geometry/style validation; NOT browser or visual acceptance',results};fs.writeFileSync(path.join(__dirname,'LOGIC_VERIFICATION.json'),JSON.stringify(report,null,2));
 console.log(`${results.length} non-browser checks passed.`);dom.window.close();
})().catch(e=>{console.error(e);process.exitCode=1;dom.window.close();});
