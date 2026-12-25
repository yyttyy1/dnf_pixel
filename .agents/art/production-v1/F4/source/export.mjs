import assert from 'node:assert/strict';
import { mkdirSync,writeFileSync } from 'node:fs';
import { renderFrames,spriteSheet } from '../../../../skills/pixelfx/engine/tools/lib/fxlib.mjs';
import { encodePNG } from '../../../../skills/pixelfx/engine/tools/lib/png.mjs';
import { clips } from './echo.mjs';
const url=s=>new URL('../'+s,import.meta.url);
const save=(s,data)=>writeFileSync(url(s),data);
const json=(s,data)=>save(s,JSON.stringify(data,null,2)+'\n');
const manifest={};
mkdirSync(url('sheets'),{recursive:true});
for(const clip of clips){
  const {id,key,base,meta}=clip, path='png/'+id+'/';
  mkdirSync(url(path),{recursive:true});
  const r=renderFrames(clip,{bg:'none'}), {w,h,frames}=r;
  const marks=renderFrames(clip,{margin:8,seed:78,bg:'none'});
  const sheet=spriteSheet(clip,r,id);
  // Pack straight RGBA. Alpha compositing onto a black transparent atlas would
  // multiply the RGB of the translucent steam by its opacity a second time.
  const dims=sheet.json.meta.size,bytes=new Uint8Array(dims.w*dims.h*4);
  for(const [i,{clear}] of frames.entries()){
    const {x,y}=sheet.json.frames[i].frame;
    for(let row=0;row<h;row++)bytes.set(clear.subarray(row*w*4,(row+1)*w*4),((y+row)*dims.w+x)*4);
    const pixels=marks.frames[i].clear;
    for(let row=0;row<h;row++) {
      const off=((row+8)*(w+16)+8)*4;
      assert.deepEqual(pixels.subarray(off,off+w*4),clear.subarray(row*w*4,(row+1)*w*4));
    }
    for(let j=3;j<pixels.length;j+=4)if(pixels[j]){
      const x=(j>>2)%(w+16)-8,y=Math.floor((j>>2)/(w+16))-8;
      assert(x>0&&x<w-1&&y>0&&y<h-1,`${id} ${i} spills at ${x},${y}`);
      if(base)assert(Math.abs(x+.5-w/2)>12||Math.abs(y+.5-h/2)>12,`${id} ${i} icon intrusion ${x},${y}`);
    }
    assert.equal(clear.some((c,k)=>k%4===3&&c!==0),i!==frames.length-1,`${id} ${i} end`);
    save(path+String(i).padStart(2,'0')+'.png',encodePNG(w,h,clear));
  }
  manifest[id]={name:meta.name,desc:meta.desc,size:meta.size,origin:meta.origin,base,key,frames:frames.length,frameMs:50,totalMs:frames.length*50,loop:false};
  save(`sheets/${id}.png`,encodePNG(dims.w,dims.h,bytes));json(`sheets/${id}.json`,sheet.json);
  console.log(id,frames.length);
}
json('manifest.json',manifest);
