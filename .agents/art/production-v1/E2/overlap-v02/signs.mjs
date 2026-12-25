// E2 / two independent cast stamps; screen px, 32 PPU. No event playback.
import { createFrame, clearFrame, painterFor, composite, hex } from '../../../../skills/pixelfx/engine/src/core/index.js';
import { encodePNG } from '../../../../skills/pixelfx/engine/tools/lib/png.mjs';
import { writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const [ink,plum,sea,ice,rust,gold,ivory,pale] =
  ['#211a34','#59415b','#198c97','#84f5ef','#c64b30','#ffbd58','#fff2c9','#fffef1'].map(hex);
const atlas = {ppu:32, image:'signs.png', coords:'top-left, +y down', clips:{}};
const w=40,h=16,W=w*9,H=h*6,pix=new Uint8Array(W*H*4);
const frame=createFrame(w+16,h+16,-8,-8);

function stamp(p,k,x,y) {
  // A hollow cut jewel; B a solid fork with two diagonal teeth. Readable in monochrome.
  const run=(dx,dy,n,c)=>p.rect(x+dx,y+dy,n,1,c);
  for(let j=-6;j<=6;j++){
    const d=Math.abs(j), r=Math.min(6,8-d);
    run(-r,j,2*r+1,ink);
    if(k===0 && d<=4){
      const e=4-d;
      run(-e,j,2*e+1,j<0?ivory:ice);
      if(d<=1)run(-1,j,3,ink);
    }
    if(k===1 && d<=4) for(let i=-4;i<=4;i++){
      const b=j+4-Math.floor((4-Math.abs(i))*.75);
      if(b>=0 && b<=2 || b===5 || b===4) run(i,j,1,b<=2?ivory:gold);
    }
  }
}

function slot(p,k,n) {
  const dark=k?rust:sea,bright=k?gold:ice;
  if(n>=0){
    p.rect(-9,-5,27,11,ink); p.rect(-8,-3,24,7,plum);
    if(n){p.rect(-8,-3,n,7,dark); p.rect(-8,-3,n,4,bright); p.rect(-8,-3,n,1,ivory);}
    for(let x=-2;x<16;x+=6) p.rect(x,-1,1,5,ink);
    if(n>=20) p.rect(-10+n,-3,2,7,pale);
  }
  stamp(p,k,n<0?0:-12,0);
}

let cell=0;
for(const k of [0,1])for(let n=-1;n<=24;n++){
  const draw=()=>{
    const p=painterFor(clearFrame(frame)).place(20,8);
    slot(p,k,n);
    return composite(frame,new Uint8ClampedArray(frame.w*frame.h*4));
  };
  const a=draw(); assert.deepEqual(a,draw());
  const cx=cell%9*w,cy=Math.floor(cell/9)*h;
  let inkPx=0;
  for(let i=0;i<a.length/4;i++)if(a[i*4+3]){
    const x=i%frame.w-8,y=Math.floor(i/frame.w)-8;
    assert(x>=1&&y>=1&&x<w-1&&y<h-1); inkPx++;
    pix.set(a.subarray(i*4,i*4+4),4*(cx+x+W*(cy+y)));
  }
  assert(inkPx>0);
  const id=(k?'B':'A')+(n<0?'':n);
  atlas.clips[id]={rect:[cx,cy,w,h],anchor:[20,8],inkPx};cell++;
}
assert.equal(cell,52);
writeFileSync(new URL('signs.png',import.meta.url),encodePNG(W,H,pix));
writeFileSync(new URL('signs.json',import.meta.url),JSON.stringify(atlas,null,2)+'\n');
console.log('52 deterministic transparent cells, no bleed.');
