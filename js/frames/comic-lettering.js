// Render independently positioned comic-lettering layers. Each remains editable.
export const LETTER_KINDS=['speech','thought','narration','sfx','whisper'];
const clamp=(v,a,b,d)=>Number.isFinite(+v)?Math.max(a,Math.min(b,+v)):d;
const col=(v,d)=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v)?v:d;
const uid=()=>globalThis.crypto?.randomUUID?.()||'letter-'+Date.now()+'-'+Math.random().toString(36).slice(2);
export function normalizeLetter(raw={}){
 const kind=LETTER_KINDS.includes(raw.kind)?raw.kind:'speech';return {id:typeof raw.id==='string'&&raw.id.length<180?raw.id:uid(),kind,text:String(raw.text??'').slice(0,500),speaker:String(raw.speaker??'').slice(0,80),x:clamp(raw.x,0,100,50),y:clamp(raw.y,0,100,25),width:clamp(raw.width,15,100,56),size:clamp(raw.size,10,80,28),angle:clamp(raw.angle,-45,45,0),ink:col(raw.ink,kind==='sfx'?'#ffd447':'#17131b'),fill:col(raw.fill,kind==='narration'?'#fff1b8':'#fffdf5'),outline:col(raw.outline,'#14131c'),opacity:clamp(raw.opacity,10,100,100),tail:['left','right','top','none'].includes(raw.tail)?raw.tail:'left'};
}
export function newLetter(kind='speech',i=0){return normalizeLetter({kind,text:kind==='sfx'?'WHOOSH!':kind==='thought'?'A thought...':kind==='narration'?'Meanwhile…':kind==='whisper'?'Shh…':'Dialogue...',x:30+(i%3)*20,y:20+(i%4)*17});}
function wrap(ctx,text,w){let lines=[];for(let para of text.split('\n')){let line='';for(const word of para.split(/\s+/)){const next=line?line+' '+word:word;if(line&&ctx.measureText(next).width>w){lines.push(line);line=word;}else line=next;while(line.length>1&&ctx.measureText(line).width>w){let i=line.length-1;while(i>1&&ctx.measureText(line.slice(0,i)).width>w)i--;lines.push(line.slice(0,i));line=line.slice(i);}}lines.push(line);}return lines;}
function rounded(ctx,x,y,w,h,r){r=Math.min(r,w/2,h/2);ctx.beginPath();ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath();}
export function renderLetters(ctx,letters,box,opts={}){
 const [x,y,w,h]=box;if(w<25||h<25)return;
 for(let raw of letters||[]){const l=normalizeLetter(raw);if(!l.text.trim())continue;const bw=Math.min(w*.99,Math.max(28,w*l.width/100)),pad=Math.max(4,Math.min(20,bw*.07));let font=Math.min(l.size,h*.26),lines=[];for(;font>=10;font-=1){ctx.font=(l.kind==='sfx'?'900 italic ':'700 ')+font+'px Arial,sans-serif';lines=wrap(ctx,l.text,bw-2*pad);if(lines.length*font*1.15<h*.62)break;}font=Math.max(font,10);ctx.font=(l.kind==='sfx'?'900 italic ':'700 ')+font+'px Arial,sans-serif';const bh=Math.min(h*.85,Math.max(font*1.15,lines.length*font*1.15)+2*pad),cx=x+clamp(w*l.x/100,bw/2,w-bw/2,w/2),cy=y+clamp(h*l.y/100,bh/2,h-bh/2,h/2);
 ctx.save();ctx.translate(cx,cy);ctx.rotate(l.angle*Math.PI/180);ctx.globalAlpha=l.opacity/100;ctx.lineWidth=Math.max(1.2,font*.085);ctx.strokeStyle=l.outline;ctx.fillStyle=l.fill;ctx.lineJoin='round';
 if(l.kind!=='sfx'){
   let [tx,ty]=l.tail==='top'?[bw*.12,-bh/2]:[l.tail==='right'?bw*.25:-bw*.25,bh/2];let dir=l.tail==='top'?-1:1;
   if(l.tail!=='none'&&l.kind==='thought'){for(let i=0;i<3;i++){ctx.beginPath();ctx.ellipse(tx+(i+1)*(l.tail==='right'?7:-7),ty+(i+1)*8*dir,Math.max(2,font*.23-i*1.5),Math.max(2,font*.19-i*1.3),0,0,Math.PI*2);ctx.fill();ctx.stroke();}}
   else if(l.tail!=='none'&&l.kind!=='narration'){ctx.beginPath();ctx.moveTo(tx-10,ty-dir*5);ctx.lineTo(tx+(l.tail==='right'?18:-18),ty+dir*Math.min(26,font*.7));ctx.lineTo(tx+12,ty-dir*5);ctx.closePath();ctx.stroke();ctx.fill();}
   if(l.kind==='whisper')ctx.setLineDash([5,4]);
   if(l.kind==='thought'){ctx.beginPath();ctx.ellipse(0,0,bw/2,bh/2,0,0,Math.PI*2);}else rounded(ctx,-bw/2,-bh/2,bw,bh,l.kind==='narration'?3:Math.min(bh*.46,bw*.18));
   ctx.stroke();ctx.fill();ctx.setLineDash([]);
 }
 ctx.textAlign='center';ctx.textBaseline='top';ctx.fillStyle=l.ink;
 const display=lines.slice(0,Math.max(1,Math.floor((bh-2*pad)/(font*1.15))));display.forEach((line,i)=>{const ty=-bh/2+pad+i*font*1.15;if(l.kind==='sfx'){ctx.lineWidth=Math.max(3,font*.15);ctx.strokeText(line,0,ty,bw-pad);ctx.fillText(line,0,ty,bw-pad);}else ctx.fillText(line,0,ty,bw-pad*2);});
 if(opts.selected===l.id){ctx.globalAlpha=1;ctx.strokeStyle='#00f6d6';ctx.lineWidth=2;ctx.setLineDash([8,5]);ctx.strokeRect(-bw/2,-bh/2,bw,bh);ctx.setLineDash([]);}
 ctx.restore();
 }
}
export function normalizeShot(raw={}){return {speaker:String(raw.speaker??'').slice(0,100),duration:clamp(raw.duration,.5,60,4),camera:['wide','medium','close-up','extreme close-up','establishing','over shoulder','top-down','POV'].includes(raw.camera)?raw.camera:'medium',motion:['hold','pan left','pan right','tilt up','tilt down','push in','pull back','tracking','shake'].includes(raw.motion)?raw.motion:'hold',transition:['cut','fade','dissolve','wipe'].includes(raw.transition)?raw.transition:'cut',notes:String(raw.notes??'').slice(0,1000)};}
export function shotManifest(pages,assets){
 let time=0,index=0;const shots=[];for(let i=0;i<pages.length;i++){const pg=pages[i];for(let j=0;j<pg.panels.length;j++){const p=pg.panels[j],s=normalizeShot(p.shot),id='p'+String(i+1).padStart(2,'0')+'-s'+String(j+1).padStart(2,'0');shots.push({id,page:i+1,panel:j+1,order:++index,startSeconds:Math.round(time*1000)/1000,durationSeconds:s.duration,endSeconds:Math.round((time+s.duration)*1000)/1000,camera:s.camera,motion:s.motion,transition:s.transition,speaker:s.speaker,notes:s.notes,caption:p.caption||'',dialogue:p.bubble||'',lettering:(p.letters||[]).map(l=>normalizeLetter(l)),artwork:assets.get(p.asset)?.name||null,frame:assets.get(p.frameAsset)?.name||null,panelGeometry:p.points,frameStyle:p.frameStyle===false?null:p.frameStyle||pg.panelStyle||null,artFit:{fit:p.fit,zoom:p.zoom,panX:p.panX,panY:p.panY},referenceResolution:[1920,1080],stillOnly:true});time+=s.duration;}}
 return {format:'spiralside-shotlist-v1',version:1,description:'Storyboard and static references only. No motion or audio has been rendered.',totalSeconds:Math.round(time*1000)/1000,shotCount:shots.length,shots};
}