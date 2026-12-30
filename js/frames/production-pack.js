// Dependency-free ZIP32 (stored entries). Local only; no service calls.
// Uses UTF-8 file names, CRC32, bounded archive sizes and explicit download.
const LIMIT=480*1024*1024;
const enc=new TextEncoder();
const table=Uint32Array.from({length:256},(_,n)=>{let c=n;for(let i=0;i<8;i++)c=(c&1)?(0xedb88320^(c>>>1)):(c>>>1);return c>>>0;});
export function crc32(bytes){let c=0xffffffff;for(let i=0;i<bytes.length;i++)c=(c>>>8)^table[(c^bytes[i])&255];return (c^0xffffffff)>>>0;}
function header(size){let bytes=new Uint8Array(size),v=new DataView(bytes.buffer);return {bytes,v};}
function safePath(name){name=String(name);if(!name||name.length>240||name.startsWith('/')||name.includes('\\')||name.split('/').some(p=>!p||p==='.'||p==='..')||/[\u0000-\u001f]/.test(name))throw Error('Invalid package filename.');return name;}
export class ProductionZip{
 constructor(){this.parts=[];this.central=[];this.offset=0;this.names=new Set();}
 async add(name,value){name=safePath(name);if(this.names.has(name))throw Error('Duplicate package file: '+name);if(this.names.size>=5000)throw Error('Too many files in this package.');let file=enc.encode(name),blob=value instanceof Blob?value:new Blob([value]);if(this.offset+blob.size>LIMIT)throw Error('Package exceeds 480 MB. Export fewer pages or shots.');let raw=new Uint8Array(await blob.arrayBuffer()),crc=crc32(raw),size=raw.length,local=header(30),v=local.v;v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(6,0x0800,true);v.setUint16(8,0,true);v.setUint16(12,33,true);v.setUint32(14,crc,true);v.setUint32(18,size,true);v.setUint32(22,size,true);v.setUint16(26,file.length,true);
 let central=header(46),c=central.v;c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x0800,true);c.setUint16(10,0,true);c.setUint16(14,33,true);c.setUint32(16,crc,true);c.setUint32(20,size,true);c.setUint32(24,size,true);c.setUint16(28,file.length,true);c.setUint32(42,this.offset,true);this.parts.push(local.bytes,file,blob);this.central.push(central.bytes,file);this.offset+=30+file.length+size;this.names.add(name);}
 finish(){let csize=this.central.reduce((n,p)=>n+p.byteLength,0),end=header(22);end.v.setUint32(0,0x06054b50,true);end.v.setUint16(8,this.names.size,true);end.v.setUint16(10,this.names.size,true);end.v.setUint32(12,csize,true);end.v.setUint32(16,this.offset,true);return new Blob([...this.parts,...this.central,end.bytes],{type:'application/zip'});}
}
export const prettyJSON=o=>JSON.stringify(o,null,2);
export const canvasPNG=c=>new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error('Image could not be encoded.')),'image/png'));
export function downloadLocal(blob,name){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);}
