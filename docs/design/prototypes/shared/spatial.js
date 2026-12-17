import {meters,xy,inside} from './fixtures.js';
export function coordinates(g){return g.type==='Point'?[g.coordinates]:g.type==='Polygon'?g.coordinates[0]:g.coordinates;}
export function extent(g){const p=coordinates(g);return [[Math.min(...p.map(a=>a[0])),Math.min(...p.map(a=>a[1]))],[Math.max(...p.map(a=>a[0])),Math.max(...p.map(a=>a[1]))]];}
export function center(g){const e=extent(g);return [(e[0][0]+e[1][0])/2,(e[0][1]+e[1][1])/2];}
export function area(g){if(g.type!=='Polygon')return 0;const p=g.coordinates[0].map(meters);return Math.abs(p.slice(1).reduce((s,b,i)=>s+p[i][0]*b[1]-b[0]*p[i][1],0))/2;}
export function distance(a,b){const p=meters(a),q=meters(b);return Math.hypot(p[0]-q[0],p[1]-q[1]);}
export function length(g){const p=coordinates(g);return p.slice(1).reduce((s,b,i)=>s+distance(p[i],b),0);}
export function circle(p,r){const [x,y]=meters(p);const ring=Array.from({length:65},(_,i)=>xy(x+Math.cos(i/64*Math.PI*2)*r,y+Math.sin(i/64*Math.PI*2)*r));return {type:'Polygon',coordinates:[ring]};}
export function buffer(g,r){
  if(!r)return g;
  if(g.type==='Point')return circle(g.coordinates,r);
  // Convex fixture footprints: local metric convex buffer, 32 samples per vertex.
  const points=coordinates(g).flatMap(p=>{const [x,y]=meters(p);return Array.from({length:32},(_,i)=>[x+r*Math.cos(i/32*Math.PI*2),y+r*Math.sin(i/32*Math.PI*2)]);}).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  const cross=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
  const lower=[],upper=[];
  for(const p of points){while(lower.length>=2&&cross(lower.at(-2),lower.at(-1),p)<=0)lower.pop();lower.push(p);}
  for(const p of points.slice().reverse()){while(upper.length>=2&&cross(upper.at(-2),upper.at(-1),p)<=0)upper.pop();upper.push(p);}
  const ring=[...lower.slice(0,-1),...upper.slice(0,-1)].map(p=>xy(...p));ring.push(ring[0]);return {type:'Polygon',coordinates:[ring]};
}
const orient=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
export function intersects(a,b){
  const p=coordinates(a),q=coordinates(b);
  if(b.type==='Point'&&a.type==='Polygon')return inside(q[0],p);
  if(a.type==='Point'&&b.type==='Point')return distance(p[0],q[0])<.001;
  if(b.type==='Polygon'&&p.some(v=>inside(v,q)))return true;
  if(a.type==='Polygon'&&q.some(v=>inside(v,a.coordinates[0])))return true;
  for(let i=1;i<p.length;i++)for(let j=1;j<q.length;j++)if(orient(p[i-1],p[i],q[j-1])*orient(p[i-1],p[i],q[j])<0&&orient(q[j-1],q[j],p[i-1])*orient(q[j-1],q[j],p[i])<0)return true;
  return false;
}
