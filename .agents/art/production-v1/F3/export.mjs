import { attacks,effects } from './warnings.mjs';
import { mkdirSync,writeFileSync } from 'node:fs';
import { createFrame,clearFrame,painterFor,composite } from '../../../skills/pixelfx/engine/src/core/index.js';
import { encodePNG } from '../../../skills/pixelfx/engine/tools/lib/png.mjs';
import assert from 'node:assert/strict';

const put=(name,data)=>writeFileSync(new URL(name,import.meta.url),data);
mkdirSync(new URL('./atlas',import.meta.url),{recursive:true});
const report={ppu:32,source:'./warnings.mjs',status:'original, unapproved v01',attacks,clips:{}};
for(const [id,fx] of Object.entries(effects)) {
  const {ms,n,size,origin,anchor,draw}=fx,[w,h]=size,cols=Math.min(4,n),tw=w*cols,th=h*Math.ceil(n/cols);
  const rgba=new Uint8Array(tw*th*4),safe=24;
  const frame=createFrame(w+safe*2,h+safe*2,-safe,-safe);
  const render=(k,d)=>{
    const p=painterFor(clearFrame(frame)).place(...origin);
    if(k<n) draw(p,k/n,d);
  };
  const frames=[];
  for(let k=0;k<4*n;k++)render(k%n);
  const samples=[];
  for(let k=0;k<9*n;k++) {
    const t=performance.now();render(k%n);samples.push(performance.now()-t);
  }
  samples.sort((a,b)=>a-b);
  const median=samples[Math.floor(samples.length/2)];
  for(let k=0;k<=n;k++) {
    render(k);
    const img=composite(frame,new Uint8ClampedArray(frame.w*frame.h*4));
    render(k);
    assert.deepEqual(img,composite(frame,new Uint8ClampedArray(img.length)),id+' repeatability');
    let visible=0;
    for(let i=0;i<img.length/4;i++) if(img[i*4+3]) {
      const x=i%frame.w-safe,y=Math.floor(i/frame.w)-safe;
      if(x<1||x>=w-1||y<1||y>=h-1) throw Error(`${id}[${k}] spill: ${x},${y}`);
      visible++;
    }
    assert.equal(visible>0,k!==n,`${id}: invalid end state`);
    if(k===n)break;
    const u=(k%cols)*w,v=Math.floor(k/cols)*h;
    for(let j=0;j<h;j++) {
      const base=((j+safe)*frame.w+safe)*4;
      rgba.set(img.subarray(base,base+w*4),((j+v)*tw+u)*4);
    }
    const t=i=>ms===null?null:Math.round(i*ms/n);
    frames.push({frame:{x:u,y:v,w,h},start:t(k),duration:ms===null?null:t(k+1)-t(k)});
  }
  const image=`atlas/${id}.png`;
  put(image,encodePNG(tw,th,rgba));
  report.clips[id]={image,size,origin,anchor,ms,frames};
  console.log(id,n,`${tw}×${th}`,`median ${median.toFixed(3)} ms`);
}
put('manifest.json',JSON.stringify(report,null,2)+'\n');
