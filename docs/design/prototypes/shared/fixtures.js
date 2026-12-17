// Deterministic, invented waterfront geometry. Never an Al Reem observation.
export const NOTICE = 'PROTOTYPE DATA — NOT SCIENTIFIC RESULTS';
export const ORIGIN = [54.412, 24.494];
export const xy = (x, y) => [ORIGIN[0] + x / 101200, ORIGIN[1] + y / 111320];
export const meters = p => [(p[0] - ORIGIN[0]) * 101200, (p[1] - ORIGIN[1]) * 111320];
export const fc = features => ({ type: 'FeatureCollection', features });
export const feature = (id, kind, name, geometry, attributes = {}) => ({ type: 'Feature', id, geometry, properties: { id, kind, name, classification: 'SYNTHETIC', source: 'THERMA illustrative fixture v1', ...attributes } });
export const poly = points => ({ type: 'Polygon', coordinates: [[...points.map(p => xy(...p)), xy(...points[0])]] });
export const rect = (x, y, w, h) => poly([[x, y], [x + w, y], [x + w, y + h], [x, y + h]]);
export const point = (x, y) => ({ type: 'Point', coordinates: xy(x, y) });
export const line = points => ({ type: 'LineString', coordinates: points.map(p => xy(...p)) });
export function inside(p, ring) {
  let result = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i], b = ring[j];
    if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) result = !result;
  }
  return result;
}
export const land = fc([
  feature('island', 'land', 'Illustrative waterfront district', poly([[-1900,-1100],[-1700,-1450],[-800,-1510],[-360,-1300],[350,-1250],[780,-980],[1100,-900],[1300,-350],[1510,-50],[1430,450],[1100,800],[900,1300],[380,1500],[-80,1320],[-330,1000],[-750,1150],[-1150,900],[-1240,500],[-1640,350],[-1740,-350]])),
  feature('west-bank', 'land', 'West bank', poly([[-5000,-3500],[-2500,-3500],[-2200,-1800],[-2260,-450],[-2040,900],[-2350,2300],[-5000,3000]])),
  feature('east-bank', 'land', 'Mangrove shore', poly([[2200,-3500],[5000,-3500],[5000,3500],[1900,3500],[1900,1600],[2200,800],[2020,-200]])),
]);
export const parks = [
  feature('park-1','park','Crescent waterfront park',poly([[-1000,700],[-730,900],[-420,810],[-370,530],[-640,390],[-900,450]]),{landCover:'Illustrative green space',area:168000}),
  feature('park-2','park','East promenade gardens',poly([[740,-500],[1020,-400],[1110,-80],[950,150],[780,30]]),{area:101000}),
  feature('park-3','park','Canal pocket park',rect(-900,-780,300,230),{area:69000}),
];
export const roads = [];
for (let i = -4; i <= 4; i++) {
  const x = i * 290;
  roads.push(feature(`road-v${i}`,'road',`${['Harbour','Crescent','Garden','Canal','Marina','East','Palm','Park','Quay'][i+4]} Avenue`,line([[x-100,-1120],[x-40,-600],[x,0],[x+90,550],[x+50,1050]]),{roadClass:i%2?'Local street':'District avenue',length:2180}));
}
for (let j = -3; j <= 3; j++) roads.push(feature(`road-h${j}`,'road',`${['South','Canal','Market','Central','Marina','Garden','North'][j+3]} Street`,line([[-1500,j*290-100],[-800,j*290],[-100,j*290+60],[700,j*290],[1200,j*290-80]]),{roadClass:'Local street',length:2700}));
roads.push(feature('bridge','road','West waterfront bridge',line([[-2650,-500],[-1600,-250],[-900,-250]]),{roadClass:'Bridge',length:1775}));
export const paths = [feature('path-1','path','Crescent walking loop',line([[-1100,500],[-950,860],[-680,1010],[-370,940],[-270,650],[-420,390],[-700,310],[-1100,500]]),{length:2310}),feature('path-2','path','East waterfront walk',line([[710,-700],[1150,-380],[1250,10],[1120,450],[850,820]]),{length:1750})];
export const buildings = [];
for (let x = -1300, col = 0; x <= 1100; x += 290, col++) for (let y = -1000, row = 0; y <= 1000; y += 290, row++) {
  const p = xy(x+85,y+70);
  if (!inside(p,land.features[0].geometry.coordinates[0]) || parks.some(f=>inside(p,f.geometry.coordinates[0]))) continue;
  for (let k=0;k<2;k++) buildings.push(feature(`building-${col}-${row}-${k}`,'building',`Block ${col+1}${String.fromCharCode(65+row)} · ${k+1}`,rect(x+k*100,y,74+(row%2)*12,110+(col%3)*17),{height:null,heightReason:'No authorized building-height source',use:col%3===0?'Mixed-use (illustrative)':'Unspecified',area:(74+(row%2)*12)*(110+(col%3)*17)}));
}
export const facilities = [
  feature('school-1','school','Harbour learning centre',point(-410,-210),{operator:'Illustrative school',occupancy:null}),
  feature('school-2','school','Crescent academy',point(-870,570),{operator:'Illustrative school',occupancy:null}),
  feature('hospital-1','hospital','Marina medical centre',point(380,320),{care:'Illustrative medical facility',capacity:null}),
  feature('bus-1','bus','Canal interchange',point(-650,-360),{routes:null}),
  feature('bus-2','bus','Central avenue stop',point(100,-110),{routes:null}),
  feature('bus-3','bus','East waterfront stop',point(850,150),{routes:null}),
];
export const hotspots = [
  feature('hotspot-1','hotspot','Canal district',poly([[-750,-450],[-350,-480],[-160,-290],[-180,10],[-420,100],[-720,-100]]),{support:'5 illustrative acquisitions',persistence:.8}),
  feature('hotspot-2','hotspot','Eastern waterfront',poly([[450,320],[740,320],[890,520],[730,790],[400,680],[350,490]]),{support:'4 illustrative acquisitions',persistence:.6}),
  feature('hotspot-3','hotspot','South quay',poly([[80,-1060],[410,-1000],[550,-760],[270,-600],[20,-730]]),{support:'5 illustrative acquisitions',persistence:.8}),
];
export const cells = [];
for(let x=-1500,col=0;x<1350;x+=150,col++) for(let y=-1200,row=0;y<1350;y+=150,row++) {
  const c=xy(x+75,y+75);
  if(!inside(c,land.features[0].geometry.coordinates[0])) continue;
  const a=Math.exp(-((x+430)**2+(y+200)**2)/360000), b=Math.exp(-((x-620)**2+(y-540)**2)/240000), d=Math.exp(-((x-250)**2+(y+850)**2)/190000);
  const value=(col*13+row*7)%31===0?null:34.5+9*a+8*b+6*d+((col*7+row*3)%9)*.23;
  cells.push(feature(`cell-${col}-${row}`,'cell',`Analytical cell ${col+1}–${row+1}`,rect(x,y,150,150),{value:value===null?null:+value.toFixed(1),ndvi:+(.12+.45*(1-a)+((col+row)%5)*.02).toFixed(2),nullReason:value===null?'Illustrative QA mask':null,unit:'°C',nativeResolution:'150 m illustrative display cells; not a sensor product',support:5}));
}
export const observations = [
  {id:'t1',date:'2023-06-18',label:'18 Jun',time:'06:51 UTC',offset:-1.8,coverage:89,gap:0},
  {id:'t2',date:'2023-07-04',label:'04 Jul',time:'06:51 UTC',offset:-.7,coverage:94,gap:16},
  {id:'t3',date:'2023-07-20',label:'20 Jul',time:'06:51 UTC',offset:0,coverage:92,gap:16},
  {id:'t4',date:'2023-08-21',label:'21 Aug',time:'06:52 UTC',offset:1.2,coverage:85,gap:32},
  {id:'t5',date:'2023-09-06',label:'06 Sep',time:'06:52 UTC',offset:-.2,coverage:91,gap:16},
];
export const optical = [{id:'v1',date:'2023-06-21',label:'21 Jun',offset:-.05},{id:'v2',date:'2023-07-16',label:'16 Jul',offset:0},{id:'v3',date:'2023-08-25',label:'25 Aug',offset:.06}];
export const allFeatures = [...hotspots,...facilities,...parks,...buildings,...roads,...paths,...cells];
export const groups = [
  ['Thermal intelligence',[['lst','Land surface temperature','cell'],['persistence','Heat persistence','cell'],['hotspots','Hotspot components','hotspot'],['grid','Analytical grid','cell']]],
  ['Environmental context',[['ndvi','NDVI','cell'],['vegetation','Vegetation cover','park'],['landcover','Historical land cover · 2021','cell'],['parks','Parks & green spaces','park']]],
  ['Urban infrastructure',[['buildings','Building footprints','building'],['roads','Road network','road'],['paths','Pedestrian paths','path'],['schools','Schools','school'],['hospitals','Hospitals','hospital'],['bus','Bus stops','bus']]],
  ['Planning',[['context','Spatial context buffer','context'],['areas','Drawn analysis areas','area'],['proposals','Intervention proposals','proposal']]],
  ['Unavailable analyses',[['population','Population exposure',null],['shadow','Building shadows',null],['impact','Intervention impact',null]]],
];
export const registry = groups.flatMap(([group,items])=>items.map(([id,name,kind])=>({id,name,kind,group,visible:['lst','hotspots','parks','buildings','roads','schools','hospitals','bus','context','areas','proposals'].includes(id),opacity:id==='lst'?.68:1,available:!!kind,reason:id==='population'?'No suitable licensed population grid':id==='shadow'?'Authorized height and shadow prerequisites missing':id==='impact'?'No calibrated impact model or evaluation evidence':null})));
export const presets = {
  thermal:['lst','hotspots','parks','buildings','roads','schools','hospitals','bus','context','areas','proposals'],
  vegetation:['ndvi','parks','roads','schools','context','areas','proposals'],
  urban:['buildings','roads','paths','parks','schools','hospitals','bus','context','areas','proposals'],
  planning:['parks','buildings','roads','paths','schools','hospitals','bus','hotspots','context','areas','proposals'],
};
export const categories = {hotspot:'Hotspot component',cell:'Thermal analytical cell',building:'Building',road:'Road',path:'Pedestrian path',school:'School',hospital:'Hospital',park:'Park',bus:'Bus stop',proposal:'Intervention proposal',area:'Analysis area'};
export const bounds = [[54.395,24.482],[54.426,24.507]];
