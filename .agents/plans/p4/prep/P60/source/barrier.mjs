// A freestanding, three-rib copper rampart; no actor and no whole-body shield.
import {writeFileSync} from 'node:fs';
import {createFrame,painterFor,composite,hex} from '../../../../../skills/pixelfx/engine/src/core/index.js';
import {encodePNG} from '../../../../../skills/pixelfx/engine/tools/lib/png.mjs';

const [ink,slate,steel,brown,brass,gold,ore,jade,ice,white,flame] =
  ['231d37','373455','6875a1','8f4d44','db7d41','ffcc67','19647b','34cbba','92ffe0','fff9ce','fd5b31'].map(hex);
function star(p,x,y,r,c){
  p.glow(x,y,2*r+2,c,.57);
  p.line(x-r+1,y,x+r-1,y,c); p.line(x,y-r,x,y+r,c);
  p.rect(x-1,y-1,3,3,white);
}
function rib(p,x,y,h,light){
  const a=y-h;
  const poly=(c,...points)=>p.poly(points.map(([u,v])=>[x+u,v]),c);
  poly(ink,[-10,y+1],[-7,a+10],[-4,a+3],[5,a-3],[12,a+8],[9,y-4],[6,y+2]);
  poly(slate,[-8,y],[-5,a+10],[4,a+1],[6,y-4]);
  poly(steel,[-6,y-3],[-4,a+11],[0,a+6],[-2,y-4]);
  poly(ore,[5,a+1],[10,a+9],[7,y-4],[3,y-2]);
  poly(brass,[-7,a+14],[-4,a+4],[5,a-1],[10,a+8],[3,a+4]);
  p.line(x-5,a+10,x+4,a,gold); p.line(x+5,a+1,x+9,a+8,white);
  for(let b=a+13;b<y-5;b+=13){
    poly(brown,[-6,b],[2,b+4],[9,b],[9,b+5],[2,b+8],[-6,b+4]);
    p.polyline([[x-5,b],[x+2,b+3],[x+8,b]],gold);
  }
  p.line(x+8,a+10,x+6,y-4,jade);
  if(h>27){
    poly(ink,[-6,a+18],[1,a+8],[8,a+17],[1,a+27]);
    poly(jade,[-4,a+18],[1,a+10],[6,a+17],[1,a+24]);
    p.tri(x-3,a+18,x+1,a+10,x+1,a+20,ice);
    p.glow(x+1,a+16,12,jade,light); p.line(x,a+14,x+2,a+17,white);
  }
}
function draw(p,i){
  if(i<8){
    const rise=[.4,.76,1,1,1,1,1,1][i];
    for(const [x,y,h] of [[-11,-18,39],[0,0,69],[11,18,50]]) {
      rib(p,x,y,Math.round(h*rise),[.1,.35,.85,.55,.29,.36,.49,.36][i]);
    }
    if(i<4) star(p,6,-Math.round(68*rise),i===2?6:3,ice);
    else star(p,8,-40-(i-4)*5,2,ice);
  }else if(i<12){ // One impact; the field must go dark on the first broken frame.
    const k=i-8;
    for(let n=0;n<9;n++){
      const x=(n%2?1:-1)*(4+(n*7)%13+(4+n%5)*k), y=-54+7*n-(3+n%6)*k+4*k*k;
      if(y>28) continue;
      const r=6-k;
      p.tri(x-r,y,x,y-r*2,x+r,y+r,n%3?jade:brass);
      p.tri(x-r,y,x,y-r*2,x,y+1,n%3?ice:gold);
      if(n%3===1)p.glow(x,y,8-k,jade,.46-.09*k);
    }
    if(!k)star(p,10,-26,12,white);
  }else if(i<16){ // Sprite centre shifted back 48: defender's actual 96 x 64 footprint.
    for(const side of [-1,1]){
      const y=32*side;
      p.polyline([[-48,y-side*11],[-48,y],[-30,y]],ice);
      p.polyline([[48,y-side*11],[48,y],[30,y]],gold);
      for(let x=-24;x<=22;x+=12) p.line(x,y,x+6,y,jade,.78);
    }
    for(let x of [-34,-6,22]) {
      x+=(i-12)*3;
      p.polyline([[x,-4],[x+5,0],[x,4]],jade,.6);
    }
  }else if(i<20){ // Separate return stroke, no pending or timeout stroke.
    const k=i-16;
    for(const [y,offset] of [[-9,0],[-4,12],[3,4]]){
      const l=-29+offset+10*k;
      p.line(l,y,l+27-6*k,y,flame); p.line(l+3,y-1,l+26-6*k,y-1,gold);
      p.glowLine(l+5,y,l+23-5*k,y,5,flame,.4);
    }
    star(p,5+k*6,-7,5-k,gold);
  }
}
const W=512,H=640,rgba=new Uint8ClampedArray(W*H*4);
for(let i=0;i<=20;i++){
  const frame=createFrame(128,128);
  draw(painterFor(frame).place(64,88),i);
  const a=composite(frame,new Uint8ClampedArray(128*128*4),null);
  if(i===20){if(a.some(x=>x))throw Error('end not empty');break;}
  for(let y=0;y<128;y++) {
    if(a[y*512+3]||a[y*512+511]||((y===0||y===127)&&a.slice(y*512,y*512+512).some(x=>x)))throw Error('clipped '+i);
    rgba.set(a.slice(y*512,y*512+512),((Math.floor(i/4)*128+y)*W+i%4*128)*4);
  }
}
writeFileSync(new URL('../art/wall.png',import.meta.url),encodePNG(W,H,rgba));
