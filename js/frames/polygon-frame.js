// Geometry-aware Frame Lab styles for real quadrilateral comic panels.
// The panel polygon is authoritative; no rectangular bitmap is stretched or clipped over it.
import {normalizeFrameDesign} from './frame-lab.js';
const clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]];
const area=p=>p.reduce((v,a,i)=>v+a[0]*p[(i+1)%p.length][1]-a[1]*p[(i+1)%p.length][0],0)/2;
const inside=(p,v)=>p.every((a,i)=>{let b=p[(i+1)%p.length];return (b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])>=-.01;});
const convex=p=>p.length===4&&area(p)>1&&p.every((a,i)=>{let b=p[(i+1)%4],c=p[(i+2)%4];return (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])>.0001;});
const bounds=p=>{let xs=p.map(v=>v[0]),ys=p.map(v=>v[1]);return [Math.min(...xs),Math.min(...ys),Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys)];};
const lerp=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
const segdist=(p,a,b)=>{let v=sub(b,a),w=sub(p,a),d=v[0]*v[0]+v[1]*v[1],t=d?clamp((w[0]*v[0]+w[1]*v[1])/d,0,1):0;return dist(p,lerp(a,b,t));};
const edgeDistance=(pts,p)=>Math.min(...pts.map((v,i)=>segdist(p,v,pts[(i+1)%pts.length])));
function offsets(points,d){
 let ls=points.map((a,i)=>{let b=points[(i+1)%points.length],dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy)||1;return {a:[a[0]-dy/l*d[i],a[1]+dx/l*d[i]],dx,dy};});
 return ls.map((b,i)=>{let a=ls[(i+ls.length-1)%ls.length],den=a.dx*b.dy-a.dy*b.dx;if(Math.abs(den)<1e-8)return points[i];let t=((b.a[0]-a.a[0])*b.dy-(b.a[1]-a.a[1])*b.dx)/den;return [a.a[0]+a.dx*t,a.a[1]+a.dy*t];});
}
export function normalizePanelStyle(raw){
 if(raw===false)return false;if(!raw||typeof raw!=='object')return null;
 const s=normalizeFrameDesign(raw);if(!['rectangle','rounded','bevel'].includes(s.shape))s.shape='rectangle';return s;
}
export function styleFromSavedFrame(frame){
 if(frame?.designVersion===2&&frame.design)return normalizePanelStyle({...frame.design,name:frame.name||frame.design.name});
 if(frame?.type==='svg'&&typeof frame.svgData==='string'){
   // Legacy SVGs lack a design object; derive a palette, never execute SVG markup.
   const colors=[...frame.svgData.matchAll(/(?:stroke|stop-color|fill)="(#[0-9a-fA-F]{6})"/g)].map(m=>m[1]);
   const unique=[...new Set(colors)].filter(c=>!/^#(?:000000|ffffff)$/i.test(c));
   return normalizeFrameDesign({name:(frame.name||'Classic frame')+' (palette)',rim:4,fill:'#0a0a14',outer:unique[0]||'#00f6d6',inner:unique[0]||'#00f6d6',accent:unique[1]||'#ff4bc4',outerWidth:.7,innerWidth:.8,accentWidth:.35,corner:'bracket',cornerSize:5,shape:'rectangle'});
 }
 return null;
}
export function effectivePanelStyle(page,panel){return panel.frameStyle===false?null:panel.frameStyle||page.panelStyle||null;}
export function polygonFrameGeometry(points,raw,pageSize=[1000,1400]){
 const s=normalizeFrameDesign(raw),[x,y,w,h]=bounds(points),base=Math.min(Math.min(...pageSize)/100*.48,Math.min(w,h)/100),u=Math.max(.05,base),ds=[s.top,s.right,s.bottom,s.left].map(v=>Math.max(0,(s.rim+v)*u));
 let inner=points.map(x=>x.slice()),factor=1;
 // Prevent extreme border settings from consuming narrow, angled panels.
 for(let i=0;i<18;i++){let out=offsets(points,ds.map(v=>v*factor));if(convex(out)&&out.every(v=>inside(points,v))&&area(out)>=area(points)*.08){inner=out;break;}factor*=.65;}
 const radius=(s.shape==='rounded'?s.radius:s.shape==='bevel'?s.cut:0)*u;
 return {outer:points,inner,style:s,u,radius,shape:s.shape==='rounded'?'rounded':s.shape==='bevel'?'bevel':'polygon',bounds:[x,y,w,h],factor};
}
function appendPoly(ctx,pts,shape='polygon',r=0){
 if(shape==='polygon'||r<=.01){pts.forEach((v,i)=>i?ctx.lineTo(...v):ctx.moveTo(...v));ctx.closePath();return;}
 const cut=pts.map((v,i)=>{let p=pts[(i+pts.length-1)%pts.length],n=pts[(i+1)%pts.length];return [lerp(v,p,Math.min(.42,r/Math.max(.01,dist(v,p)))),lerp(v,n,Math.min(.42,r/Math.max(.01,dist(v,n))))];});
 cut.forEach(([a,b],i)=>{if(i===0)ctx.moveTo(...a);else ctx.lineTo(...a);if(shape==='rounded')ctx.quadraticCurveTo(...pts[i],...b);else ctx.lineTo(...b);});ctx.closePath();
}
export function clipPanelOpening(ctx,g){ctx.beginPath();appendPoly(ctx,g.inner,g.shape,g.radius);ctx.clip();}
export function openingBounds(g){return bounds(g.inner);}
function ringPath(ctx,g){ctx.beginPath();appendPoly(ctx,g.outer);appendPoly(ctx,g.inner,g.shape,g.radius);}
function strokePoly(ctx,pts,color,w,shape='polygon',r=0){if(w<=0)return;ctx.strokeStyle=color;ctx.lineWidth=w;ctx.beginPath();appendPoly(ctx,pts,shape,r);ctx.stroke();}
function spiral(ctx,x,y,r,turns,hand,angle,mode,steps=55){ctx.beginPath();for(let i=0;i<=steps;i++){const t=i/steps,R=r*(mode==='logarithmic'?Math.exp(2.8*(t-1)):mode==='golden'?Math.pow((1+Math.sqrt(5))/2,4*turns*(t-1)):t),a=angle+hand*t*turns*Math.PI*2;const xx=x+Math.cos(a)*R,yy=y+Math.sin(a)*R;i?ctx.lineTo(xx,yy):ctx.moveTo(xx,yy);}ctx.stroke();}
function decorate(ctx,g){
 const s=g.style,u=g.u,[x,y,w,h]=g.bounds;if(!w||!h)return;
 if(s.pattern!=='none'&&s.patternOpacity>0){ctx.save();ctx.globalAlpha=s.patternOpacity/100;ctx.fillStyle=s.accent;ctx.strokeStyle=s.accent;ctx.lineWidth=Math.max(.45,u*.14);
 let step=Math.max(u*(s.pattern==='spirals'?6:2),Math.sqrt(w*h/850),6);
 if(s.pattern==='scanlines'){for(let yy=y;yy<y+h;yy+=Math.max(3,step*.45)){ctx.beginPath();ctx.moveTo(x,yy);ctx.lineTo(x+w,yy);ctx.stroke();}}
 else if(s.pattern==='hatch'){for(let a=x-h;a<x+w;a+=step){ctx.beginPath();ctx.moveTo(a,y+h);ctx.lineTo(a+h,y);ctx.stroke();}}
 else for(let yy=y+step/2;yy<y+h;yy+=step)for(let xx=x+step/2;xx<x+w;xx+=step){
   // Skip deep inside the aperture; the even-odd clip handles all boundary tiles.
   if(inside(g.inner,[xx,yy])&&edgeDistance(g.inner,[xx,yy])>step*.75)continue;
   if(s.pattern==='halftone'){ctx.beginPath();ctx.arc(xx,yy,step*.17,0,Math.PI*2);ctx.fill();}
   if(s.pattern==='stars'){ctx.beginPath();ctx.moveTo(xx-step*.2,yy);ctx.lineTo(xx+step*.2,yy);ctx.moveTo(xx,yy-step*.2);ctx.lineTo(xx,yy+step*.2);ctx.stroke();}
   if(s.pattern==='circuit'){ctx.beginPath();ctx.moveTo(xx-step*.34,yy-step*.2);ctx.lineTo(xx,yy-step*.2);ctx.lineTo(xx,yy+step*.25);ctx.lineTo(xx+step*.3,yy+step*.25);ctx.stroke();}
   if(s.pattern==='spirals')spiral(ctx,xx,yy,step*.36,s.spiralTurns,1,0,s.spiralMode,40);
 }ctx.restore();}
 if(s.effect!=='none'&&s.effectOpacity>0){ctx.save();ctx.globalAlpha=s.effectOpacity/100*.7;ctx.lineWidth=Math.max(.55,u*.18);ctx.strokeStyle=s.accent;
 g.outer.forEach((a,i)=>{let b=g.outer[(i+1)%4],len=dist(a,b)||1,dx=(b[0]-a[0])/len,dy=(b[1]-a[1])/len,n=[-dy,dx],step=Math.max(10,u*4),count=Math.min(30,Math.floor(len/step));
 for(let j=1;j<count;j++){let t=j/count,c=lerp(a,b,t),depth=u*(s.effect==='speed'?4:s.effect==='frost'?2.8:1.6);ctx.beginPath();ctx.moveTo(...c);if(s.effect==='ornate'){ctx.quadraticCurveTo(c[0]+n[0]*depth+dx*step*.2,c[1]+n[1]*depth+dy*step*.2,c[0]+dx*step*.55,c[1]+dy*step*.55);}else if(s.effect==='circuit'){ctx.lineTo(c[0]+n[0]*depth,c[1]+n[1]*depth);ctx.lineTo(c[0]+n[0]*depth+dx*step*.38,c[1]+n[1]*depth+dy*step*.38);}else{ctx.lineTo(c[0]+n[0]*depth+dx*step*.32,c[1]+n[1]*depth+dy*step*.32);if(s.effect==='frost')ctx.lineTo(c[0]+dx*step*.65,c[1]+dy*step*.65);}ctx.stroke();}
 });ctx.restore();}
 if(s.corner==='none')return;
 g.outer.forEach((v,i)=>{const iv=g.inner[i],hand=i%2===0?1:-1,col=i%2===0?s.inner:s.accent,c=lerp(v,iv,.48),available=Math.min(edgeDistance(g.outer,c),edgeDistance(g.inner,c)),R=Math.min(s.cornerSize*u*.58,Math.max(0,available*.82)),width=Math.max(.65,Math.min(u*.38,R*.24));if(R<.5)return;ctx.save();ctx.strokeStyle=col;ctx.fillStyle=col;ctx.lineWidth=width;ctx.lineCap='round';ctx.lineJoin='round';if(s.glow>0){ctx.shadowColor=col;ctx.shadowBlur=s.glow*u*.5;}
 if(s.corner==='spiral'){ctx.lineWidth=Math.max(.45,Math.min(width,R/(s.spiralTurns*3.6)));spiral(ctx,c[0],c[1],R,s.spiralTurns,hand,Math.atan2(iv[1]-v[1],iv[0]-v[0]),s.spiralMode,Math.ceil(s.spiralTurns*45));}
 else if(s.corner==='diamond'){ctx.beginPath();ctx.moveTo(c[0],c[1]-R);ctx.lineTo(c[0]+R,c[1]);ctx.lineTo(c[0],c[1]+R);ctx.lineTo(c[0]-R,c[1]);ctx.closePath();ctx.fill();}
 else if(s.corner==='rivet'||s.corner==='dot'){ctx.beginPath();ctx.arc(...c,R*.65,0,Math.PI*2);s.corner==='dot'?ctx.fill():ctx.stroke();if(s.corner==='rivet'){ctx.beginPath();ctx.arc(...c,R*.2,0,Math.PI*2);ctx.fill();}}
 else if(s.corner==='frost'){for(let j=0;j<6;j++){let a=j*Math.PI/3;ctx.beginPath();ctx.moveTo(c[0]-Math.cos(a)*R*.75,c[1]-Math.sin(a)*R*.75);ctx.lineTo(c[0]+Math.cos(a)*R*.75,c[1]+Math.sin(a)*R*.75);ctx.stroke();}}
 else if(s.corner==='slash'){ctx.beginPath();ctx.moveTo(c[0]-R*.65,c[1]+R*.65);ctx.lineTo(c[0]+R*.65,c[1]-R*.65);ctx.stroke();}
 else {let prev=g.outer[(i+3)%4],next=g.outer[(i+1)%4],a=lerp(v,prev,Math.min(.15,s.cornerSize*u/Math.max(1,dist(v,prev)))),b=lerp(v,next,Math.min(.15,s.cornerSize*u/Math.max(1,dist(v,next))));ctx.beginPath();ctx.moveTo(...lerp(c,a,.55));ctx.lineTo(...c);ctx.lineTo(...lerp(c,b,.55));ctx.stroke();}
 ctx.restore();});
}
export function renderPolygonFrame(ctx,g){
 const s=g.style,u=g.u;
 // Fill/stroke FX are clipped to the ring. The aperture is truly open on every angled panel.
 ctx.save();ringPath(ctx,g);ctx.clip('evenodd');ctx.globalAlpha=s.opacity/100;ctx.fillStyle=s.fill;ringPath(ctx,g);ctx.fill('evenodd');ctx.globalAlpha=1;
 decorate(ctx,g);
 ctx.globalAlpha=s.outerOpacity/100;strokePoly(ctx,g.outer,s.outer,s.outerWidth*u*2);ctx.globalAlpha=1;
 let gr=ctx.createLinearGradient(g.bounds[0],g.bounds[1],g.bounds[0]+g.bounds[2],g.bounds[1]+g.bounds[3]);gr.addColorStop(0,s.inner);gr.addColorStop(1,s.accent);
 if(s.glow>0){ctx.shadowColor=s.inner;ctx.shadowBlur=s.glow*u*.5;}
 strokePoly(ctx,g.inner,gr,s.innerWidth*u*2,g.shape,g.radius);ctx.shadowBlur=0;strokePoly(ctx,g.inner,s.accent,s.accentWidth*u,g.shape,g.radius);
 ctx.restore();
}
