import {clips} from './effects.mjs';
import {createFrame,clearFrame,painterFor,composite} from '../../../../skills/pixelfx/engine/src/core/index.js';
import {encodePNG} from '../../../../skills/pixelfx/engine/tools/lib/png.mjs';
import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const save=(file,bytes)=>writeFileSync(new URL('../'+file,import.meta.url),bytes);
const atlas={ppu:32,origin:'top left, +Y down; mirror W-x when facing left',facing:1,blend:'straight RGBA, nearest, no mip',clips:{}};
let total=0,spill=0;
for(const [name,{draw,n,...meta}] of Object.entries(clips)){
  const [w,h]=meta.size,pad=32,frame=createFrame(w+2*pad,h+2*pad,-pad,-pad),width=w*4,height=h*Math.ceil(n/4),px=new Uint8Array(width*height*4);
  const paint=k=>draw(painterFor(clearFrame(frame)).place(...meta.origin),k/n);
  const render=k=>{paint(k);return composite(frame,new Uint8ClampedArray(frame.w*frame.h*4));};
  const frames=[];let edge=0;
  for(let k=0;k<=n;k++){
    const img=render(k);assert.deepEqual(render(k),img,name+' unstable');
    const sx=k%4*w,sy=Math.floor(k/4)*h;let count=0;
    for(let i=3;i<img.length;i+=4)if(img[i]){
      const x=(i>>2)%frame.w-pad,y=Math.floor((i>>2)/frame.w)-pad;
      if(x<1||x>=w-1||y<1||y>=h-1){edge++;continue;}
      count++;px.set(img.subarray(i-3,i+1),((sy+y)*width+sx+x)*4);
    }
    assert.equal(count>0,k<n,name+' #'+k);if(k===n)break;
    let at=j=>Math.round(j*meta.ms/n);
    frames.push({frame:{x:sx,y:sy,w,h},start:at(k),duration:at(k+1)-at(k)});total++;
  }
  const stats=Array.from({length:9*n},(_,i)=>{const t=performance.now();paint(i%n);return performance.now()-t;}).sort((a,b)=>a-b);
  const median=stats[Math.floor(stats.length/2)];assert(median<2,name+' slow');
  if(edge)console.error(name,'unsafe pixels',edge);spill+=edge;
  const image='atlas/'+name+'.png';save(image,encodePNG(width,height,px));
  atlas.clips[name]={...meta,image,frames};
}
assert.equal(spill,0);save('atlas.json',JSON.stringify(atlas,null,2)+'\n');
console.log(Object.keys(clips).length,'clips,',total,'RGBA frames: deterministic, final clear, safe margin, median <2ms each');
