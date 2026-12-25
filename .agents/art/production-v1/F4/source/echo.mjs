// F4 • Original overlays. Coordinates relative to the centre edge of the UI slot.
import { readFileSync } from 'node:fs';
import { hex } from '../../../../skills/pixelfx/engine/src/core/color.js';
const spec = JSON.parse(readFileSync(new URL('../../U1/ui.json', import.meta.url)));
if (spec.version !== 'U1.1') throw Error('Re-check HUD metrics');
const C = Object.fromEntries(Object.entries({
  o:'outline', i:'ink', w:'highlight', b:'bronze', c:'copper', g:'focus', a:'brass',
  s:'success', q:'aqua', m:'mp', h:'hp', p:'danger', r:'rim', f:'face', u:'raised', t:'text',
}).map(([k,v])=>[k,hex(spec.palette[v])]));

// Distances are whole pixels; mirrored pairs straddle x = -0.5 rather than x = 0.
const sides = [-1,1], mirror=(x,s)=>s>0?x:-1-x;
function star(p,x,y,r,c=C.g) {
  if(r<1)return;
  p.line(x-r+1,y,x+r-1,y,c);p.line(x,y-r,x,y+r,c);
  if(r>2) p.rect(x-1,y-1,3,3,c);
  if(r>1) {p.line(x,y-1,x,y+1,C.w);p.line(x-1,y,x+1,y,C.w);}
}
function wing(p,n) {
  const span=[2,4,6,8,15,23,28,28,28,28,28,28,27,24,15,8,3][n];
  for(const s of sides){
    const x=u=>mirror(12+u,s), y=[-3,0,4,-2,-6,-8,-7][Math.min(n,6)];
    for(let a=0;a<3;a++) {
      const len=span-a*5;
      if(len<1) continue;
      for(let j=0;j<len;j++) {
        const k=y+4*a+Math.min(5,Math.floor((len-j)/4)), h=Math.min(4,len-j);
        p.line(x(j),k,x(j),k+h-1,C.b);
        p.px(x(j),k,n===4?C.w:a===2?C.c:C.g);
        if(h>2) p.px(x(j),k+1,j===3*(n-3)?C.w:a===0?C.a:C.c);
      }
    }
    star(p,x(span),y, [0,0,0,1,3,4,3,2,1,0][n]||0);
    if(n>=6&&n<=13) star(p,x(s<0?9:13),-7-(n-6),[1,2,3,2,1,0,0,0][n-6]);
    if(n>=5&&n<15){
      const j=n-5, a=x(1+j), b=9+Math.floor(j/3);
      p.line(a,b,a+s*3,b-2,C.c);p.px(a,b,C.g);
    }
  }
}

function arrival(p,n) {
  // Two highlights run the frame from lower left to upper right. No item in flight.
  for(const s of sides){
    const k=[0,4,10,20,31,44,55,61,62,62,62,62][n];
    for(let j=0;j<13&&n<9;j++) {
      const d=k-j;if(d<0)break;
      const x=Math.min(31,d)-16,y=15-Math.max(0,d-31);
      p.px(s<0?-1-y:x,s<0?-1-x:y,j<5?C.w:j<9?C.q:C.r);
    }
    if(s>0||k<61) {
      const x=Math.min(31,k)-16, y=15-Math.max(0,k-31);
      star(p,s<0?-1-y:x,s<0?-1-x:y,[1,2,1,2,3,2,3,5,4,3,2,1][n],C.q);
    }
  }
  if(n>=7)star(p,20+(n-7),-10-(n-7),[0,1,2,1,0][n-7],C.q);
}

function clasps(p,n) {
  const gap=[7,5,2,-1,0,0,0,0,0][n];
  for(const s of sides) {
    for(let j=-6;j<=6;j++) {
      if(Math.abs(j)>Math.min(n*2+2,6,2*(9-n)))continue;
      const a=mirror(16+gap+Math.floor(Math.abs(j)*.7),s);
      p.line(a,j,a+s*2,j,C.f);p.px(a,j,n===3?C.w:C.q);
      if(Math.abs(j)<4)p.px(a+s,j,C.m);
    }
    if(n>=3&&n<=6)for(const sy of sides) {
      const y=mirror(7+(n-3)*2,sy);
      p.line(mirror(16,s),y,mirror(16,s),y+sy*(6-n),C.q);
      p.px(mirror(16,s),y,C.w);
    }
  }
}

function plume(p,n){
  for(const s of sides){
    for(let q=0;q<2;q++){
      const k=n-2*q;if(k<0||k>14)continue;
      const y=[6,5,3,-1,-8,-12,-14,-15,-15,-15,-16,-16,-17,-18,-19][k]+q*7;
      const w=[2,4,7,10,12,12,12,12,12,12,11,9,7,4,2][k];
      for(let i=0;i<w;i++) {
        const x=mirror(i,s), a=y+Math.floor(i*.75), h=Math.min(q?4:6,w-i+1);
        p.line(x,a,x,a+h-1,q?C.f:C.b);p.line(x,a,x,a+h-2,q?C.q:C.g);
        p.px(x,a,k===4||i<4?C.w:q?C.q:C.a);
        if(i===2&&k===5) star(p,x,a,3);
      }
    }
    for(let j=0;j<3;j++){
      const k=n-2*j-(s<0?0:1);if(k<0||k>10)continue;
      const x=mirror(14+j*3,s),y=16-k*3-j*2;
      p.line(x,y,x,y+Math.min(5,k,10-k),j===1?C.q:C.c);
      star(p,x,y,[0,0,0,1,2,2,1,1,0,0,0][k],j===1?C.q:C.g);
    }
    if(n<9)p.line(mirror(2+n,s),15,mirror(6+n,s),15,n===3?C.w:C.q);
  }
}

function forge(p,n){
  // Heat meets along the lower rim, then two asymmetric showers cool on the way down.
  if(n<9){
    for(const s of sides){
      const x=[13,10,6,0,0,2,6,10,14][n],y=[17,16,16,15,15,16,16,16,16][n];
      p.line(mirror(x,s),y,mirror(x+6,s),y,C.g);
      p.line(mirror(x,s),y+1,mirror(x+4,s),y+1,C.h);
      if(n<6)star(p,mirror(x,s),y, n===3?3:1);
    }
  }
  for(const s of sides)for(let k=0;k<4;k++){
    const t=n-3-k%2-(s===1&&k>1?1:0);if(t<0||t>8-k%2)continue;
    const x=mirror(16+Math.round(t*[1.26,1.05,.62,1.25][k]),s);
    const y=Math.round(13-[10,7,4,3][k]*t+(10-k*2)*t*t/10)+(s>0?1:0);
    const head=t<3?C.w:t<6?C.g:C.h;
    p.line(x,y,x-s,y+(t<4?4:-1),t<5?C.h:C.b);
    p.px(x,y,head);if(t===2&&k===0)star(p,x,y,3,C.g);
    if(k===1&&t>=1&&t<=4)star(p,x+s*2,y,[0,1,3,2,1][t],C.p);
  }
}

function jewel(p,n){
  const y=[-16,-16,-16,-16,-17,-18,-19,-19,-19,-19,-19,-19,-19,-20,-20][n];
  for(const s of sides){
    const radius=[1,1,2,3,4,5,4,4,4,4,4,3,3,2,1][n];
    for(let i=0;i<radius;i++){
      const x=mirror(i,s),h=radius-i;
      p.line(x,y-h+1,x,y+h-1,s<0?C.a:C.g);
      p.px(x,y-h+1,C.w);p.px(x,y+h-1,C.c);
      if(i===0)p.px(x,y,C.w);
    }
    if(n<11){
      const a=[14,10,4,-6,-14,-16,-16,-16,-16,-16,-16][n];
      p.line(mirror(16,s),a,mirror(16,s),Math.min(15,a+7),C.g);
      if(n>=4) p.line(mirror(15,s),-16,mirror(Math.max(4,15-4*(n-4)),s),-16,n===5?C.w:C.g);
      if(n<6)star(p,mirror(16,s),a,2);
    }
    if(n>=4&&n<13)star(p,mirror(7+n-4,s),-17+(s<0?-2:0),[1,2,3,2,1,1,1,0,0][n-4]);
  }
}

function ash(p,n) {
  for(const s of sides){
    // Cool and fall outside the intact item; no slash, crack or impact shake.
    const y=[-13,-12,-10,-7,-3,2,7,12,16,18,20,21][n];
    const x=mirror(18,s);
    if(n<7) p.line(x,y-2,x,y+2,n<3?C.h:C.b);
    for(let i=0;i<3;i++){
      let a=n-2*i-(s<0?0:1);if(a<0||a>8)continue;
      let b=mirror(17+i*3+Math.round(Math.sin(a*.6+i)),s),v=-14+Math.round(2*a+.26*a*a);
      p.rect(b,v,2,a>6?1:3,a<2?C.p:a<5?C.h:C.r);
      if(a===2||a===3){p.px(b,v+3,C.b);p.px(b+1,v-1,C.p);}
      if(a===5)p.px(b,v-1,C.b);
    }
  }
}

function denial(p,n){
  const r=[18,16,17,19,18,18,18,18][n];
  for(const s of sides){
    const x=mirror(r,s),h=[2,5,6,6,5,4,2,1][n];
    p.line(x,-h,x,h,C.h);p.line(x+s,-h+1,x+s,h-1,C.p);
    if(n<5){p.px(x-s,h,C.h);p.px(x-s,-h,C.h);}
  }
}

const tea=[
  '.......aaaacccc........',
  '....aaggggggcccb.......',
  '..awwpbbbbbbbhhac......',
  '.awqsssssssggpbbac.....',
  '.awwaaaaaaaaaaaacc.aaa.',
  '.awrrqqqqqqqqqrrfcac.bc',
  '..arwwqqqqqqqqrfbc...bc',
  '..crwwqqqwwqqqufbc..bc.',
  '...crqqqwaawqufbcccbc..',
  '....crqqcaacuubbb......',
  '.....cffuffffbb........',
  '......accccccb.........',
  '..aaaaabbbbbbaaaac.....',
  '...ccaaaaaaaaaccb......',
  '.....bbbbbbbbbb........',
];
function steam(p,n){
  const dy=n<3?3-n:n>16?n-16:0;
  p.sprite(tea,C,-11,-4+dy);
  for(let j=0;j<3;j++) {
    const t=n-2*j;if(t<1)continue;
    for(let i=Math.max(0,t-7);i<t&&i<13;i++){
      const x=-6+j*5+Math.round(1.5*Math.sin(i*.65-t*.38+j)), y=-5-i;
      p.blend(x,y,C.q,.85-.04*i);p.blend(x+1,y,C.w,.65-.04*i);
    }
  }
  for(const s of sides){
    const t=n-(s===1?7:3);if(t<0||t>10)continue;
    const x=mirror(15,s),y=6-2*t,c=s===1?C.m:C.s;
    p.rect(x-1,y-3,3,7,c);p.rect(x-3,y-1,7,3,c);p.px(x,y,C.w);
  }
}

// ID, motion, visible holds (one additional blank hold is exported), key frame, preview base.
export const clips = [
  ['first_clear',wing,17,6,'bell-clasp','首通','铜铃外沿双翼先俯后扬，星芒散去'],
  ['acquire',arrival,12,7,'windstep_boots','掉落入袋','双线顺物品框汇向右上方的银星'],
  ['equip',clasps,9,4,'tempered_blade','换装','两侧青扣合拢，沿槽边发出青芒'],
  ['level_up',plume,17,6,null,'升级','双羽逐级上升，外侧三束流光跟随'],
  ['craft',forge,13,5,'tempered_blade','制作','敲响下沿，两簇错开迸出的铜火星冷却'],
  ['enhance_ok',jewel,15,6,'worn_sword','强化成功','金线自下沿合到剑格，结出金晶'],
  ['enhance_miss',ash,12,5,'worn_sword','强化失败','外缘火花熄灭下坠，物品和槽框保持完整'],
  ['rest',steam,20,10,null,'休整','暖药盏冒出三缕热气，左右交错生出回复记号'],
  ['denied',denial,8,2,'tempered_blade','未提交','短暖色侧括号内收后回弹，无闪光'],
].map(([id,fn,steps,key,base,name,desc])=>{
  const width=fn===wing?96:56;
  const meta={name,desc,tags:['F4','HUD'],options:{seed:1},size:[width,52],origin:[width/2,26],
    duration:steps/20,fps:20,loop:false,bg:'dark'};
  const draw=(p,t)=>{const i=Math.floor(t*20+.0001);if(i>=0&&i<steps)fn(p,i);};
  return {id,key,base,meta,mod:{meta,draw}};
});
