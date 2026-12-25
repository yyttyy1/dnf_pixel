// F3 · Original pixelfx drawings. Local coordinates in px at 32 PPU; +x is forward, +y down.
import { readFileSync } from 'node:fs';
import { hex } from '../../../skills/pixelfx/engine/src/core/index.js';

function rows(name) {
  const [head,...body] = readFileSync(new URL(name,import.meta.url),'utf8').trim().split(/\r?\n/);
  return body.map(r => Object.fromEntries(head.split(',').map((k,i)=>[k,r.split(',')[i]])));
}
const actors = rows('../../../../Config/Enemy.csv');
const paint = rows('../../swordsman/2026-12-25/H7/palette.csv');
const sample = k => hex(paint.find(a=>a.key===k).hex_srgb);
const night = sample('i'), shell = sample('l'), frost = sample('5');
const [wine,rust,red,apricot,gold,straw,sea,sky,foam] =
  ['#65253c','#ac3543','#f05138','#ff9357','#ffc153','#fff2a5','#184769','#2dcfb6','#a2ffe5'].map(hex);
const tau = Math.PI*2;
export const attacks = Object.fromEntries(rows('../../../../Config/EnemyAttack.csv').map(a=>{
  const radius = +actors.find(b=>b.Id===a.EnemyId).Radius, stone=a.Id==='thrower_stone';
  const travel = +a.Speed * a.ActiveMs / 1000;
  const bounds = a.Shape==='line' ? [-radius,-a.RangeDepth/2-12,travel+radius,a.RangeDepth/2+12] :
    [-a.RangeX/2-(stone?10:12),-a.RangeDepth/2-(stone?8:10),+a.RangeX/2+(stone?10:12),+a.RangeDepth/2+(stone?8:10)];
  return [a.Id,{name:a.Name,enemy:a.EnemyId,phase:+a.Phase,warning:+a.WarningMs,active:+a.ActiveMs,
    recovery:+a.RecoveryMs,breakable:+a.Interruptible===1,wallStun:+a.WallStun===1,radius,travel,
    shape:travel?'sweep':stone?'rect':'ellipse',bounds,origin:travel?'X, ChargeAxisY':'TargetX, TargetY'}];
}));

// Opaque rails stay fixed; only the inlaid bronze, sparks and countdown travel.
function inset(p,x,y,w,h,c) {
  if(w<12 || p.sn || p.fx<0 || p.cs!==1 || p.fade!==1) return p.rect(x,y,w,h,c);
  const u=p.cellX(x,y)-p.ox,v=p.cellY(x,y)-p.oy;
  if(u<0 || v<0 || u+w>p.w || v+h>p.h) return p.rect(x,y,w,h,c);
  for(let i=0;i<h;i++) {
    const j=(i+v)*p.w+u;
    p.C.fill(c,j,j+w);
  }
}
function diamond(p,x,y,r,shade,shine=shell) {
  for(let k=-r;k<=r;k++) {
    const d=r-Math.abs(k); p.rect(x-d,y+k,d*2+1,1,night);
    if(d>=2) p.rect(x-d+2,y+k,2*d-3,1,k>0?shade:shine);
  }
}
function arrow(p,x,y,n,color) {
  for(let i=0;i<n;i++) {
    const q=x-i*10;
    for(let j=-10;j<=10;j++) {
      const k=q-Math.floor(Math.abs(j)*.8);
      inset(p,k-7,y+j,10,1,night);
      if(Math.abs(j)<9) inset(p,k-5,y+j,6,1,j>0?red:color);
      if(Math.abs(j)<8) inset(p,k-1,y+j,2,1,straw);
    }
  }
}
function rail(p,a,s,dist=a.travel) {
  const [lo,,,hy]=a.bounds, hi=dist+a.radius, len=hi-lo;
  const step=a.wallStun?3:a.radius===24?1:2, color=s>.8?straw:gold;
  for(let y=-hy;y<hy;y++) {
    const v=hy-Math.abs(y+.5);
    const alpha=(v<10 ? .22 : .11)+.09*s;
    // A prepacked translucent span leaves the floor legible even in the last key.
    const ink=v<2?night:v<4?color:v<6?rust:v<7?night:(red&0xffffff)|(Math.round(255*alpha)<<24);
    inset(p,lo,y,len,1,ink);
  }
  for(const side of [-1,1]) {
    const x=side>0?hi-1:lo;
    for(let i=0;i<5;i++) inset(p,x-i*side,-hy,1,hy*2,i===2||i===3?gold:night);
    for(const t of [-1,1]) {
      const y=t>0?hy-1:-hy;
      for(let k=1;k<=10;k++) inset(p,x-side*(14-k),y-t*k,3,1,k<9?red:night);
      diamond(p,x-side*8,y-t*8,6,red);
    }
  }
  for(const sign of [-1,1]) {
    const y=sign>0?hy-4:3-hy, t=sign>0?hy-8:6-hy;
    for(let x=lo+20;x<hi-20;x+=24) {
      inset(p,x,t,8,2,wine); inset(p,x+2,t,4,2,apricot);
    }
    inset(p,lo+15,y,Math.floor((len-30)*s),1,shell);
    diamond(p,lo+15+Math.round((len-30)*s),y-sign*3,5,apricot,frost);
  }
  for(let x=lo+15;x<hi-16;x+=16) inset(p,x,-1,9,2,rust);
  for(let i=lo+26+Math.floor(48*s);i<hi-18;i+=48) {
    if(i-(step-1)*10>lo+17) arrow(p,i,0,step,color);
  }
  if(len>=step*10+32 && len<90) arrow(p,hi-18,0,step,color);
}

function target(p,a,s) {
  const [,,rx,ry]=a.bounds, color=s>.8?straw:gold;
  const glow=(red&0xffffff)|(Math.round(36+24*s)<<24);
  for(let i=0;i<6;i++) inset(p,-rx+i,-ry+i,2*(rx-i),2*(ry-i),[night,night,apricot,wine,night,glow][i]);
  for(const sx of [-1,1]) for(const sy of [-1,1]) {
    const x=sx>0?rx-1:-rx,y=sy>0?ry-1:-ry;
    for(let i=2;i<=5;i++) {
      inset(p,x-(sx>0?19:-2),y-sy*i,18,1,color);
      inset(p,x-sx*i,y-(sy>0?19:-2),1,18,color);
    }
    diamond(p,x-7*sx,y-7*sy,6,red);
  }
  const ax=39-Math.round(s*24), ay=27-Math.round(s*16);
  for(let j=-ay;j<=ay;j++) {
    let ext=Math.round(ax*Math.sqrt(1-(j/ay)**2));
    const prev=Math.round(ax*Math.sqrt(1-(Math.max(Math.abs(j)-1,0)/ay)**2));
    for(let x=ext;x<=prev;x++)for(const sign of [-1,1]) {
      inset(p,x*sign-2,j-2,5,5,night);
    }
  }
  for(let i=0;i<320;i++) {
    const x=Math.round(ax*Math.cos(i*tau/320)), y=Math.round(ay*Math.sin(i*tau/320));
    inset(p,x-1,y-1,2,2,color);
  }
  for(const k of [-1,1]) {
    inset(p,k*ax-4,-2,9,4,wine); inset(p,k*ax-3,-1,7,2,shell);
    inset(p,-2,k*ay-4,4,9,wine); inset(p,-1,k*ay-3,2,7,shell);
  }
  diamond(p,0,0,7,red,straw);
}

function slam(p,a,s) {
  const [,,rx,ry]=a.bounds, color=s>.75?straw:apricot;
  const fill=(red&0xffffff)|(Math.round(42+20*s)<<24);
  for(let y=-ry;y<ry;y++) {
    for(let i=0;i<5;i++) {
      const x=Math.round((rx-i*2)*Math.sqrt(Math.max(0,1-((y+.5)/(ry-i*2))**2)));
      if(x>0) inset(p,-x,y,2*x,1,[night,color,rust,night,fill][i]);
    }
  }
  for(let i=0;i<12;i++) {
    const b=tau*i/12, cs=Math.cos(b),sn=Math.sin(b);
    const x=Math.round((rx-11)*cs),y=Math.round((ry-10)*sn);
    const join=(r,w)=>[x-Math.round(r*cs+w*sn), y-Math.round(r*sn-w*cs)];
    p.poly([join(-5,-9),join(10+6*s,0),join(-5,9)],night);
    p.poly([join(-3,-5),join(6+6*s,0),join(-3,5)],red);
    diamond(p,x,y,5,rust,i/12<=s?frost:gold);
  }
  for(let j=0;j<8;j++) {
    const b=tau*(j/8+.06*s),r=1-s*.6;
    for(let i=0;i<45;i++) {
      const k=b+i*.012,x=Math.round(50*r*Math.cos(k)),y=Math.round(21*r*Math.sin(k));
      inset(p,x-1,y-1,3,3,wine); inset(p,x,y,1,1,color);
    }
  }
}

// Both symbols share a shield contour. An actual gap, not a hue shift, signals a break window.
function seal(p,open) {
  const glyph = open ? [
    '......##..#.....','....###..####...','.#####..#######.',
    '######..########','#####..#########','####..##########',
    '#####....#######','######....######','########..######',
    '.######..######.','.#####..#######.','..###..#######..',
    '...#..#######...','.....#######....','.....######.....','.......##.......',
  ] : [
    '.......##.......','.....######.....','..############..',
    '################','################','#######..#######',
    '######....######','#####......#####','######....######',
    '.######..######.','.##############.','..############..',
    '...##########...','....########....','.....######.....','.......##.......',
  ];
  for(let k=0;k<2;k++)glyph.forEach((row,y)=>[...row].forEach((ch,x)=>{
    if(ch!== '#')return;
    const u=x*2-16+(open?(x>7?2:-2):0),v=y*2-16;
    if(!k) inset(p,u-2,v-2,6,6,night);
    else inset(p,u,v,2,2,row[x-1]!=='#'||glyph[y-1]?.[x]!=='#'||(!open&&(row[x+1]!=='#'||glyph[y+1]?.[x]!=='#'))?shell:
      open?(y<8?gold:apricot):(x<8?sample('T'):sample('I')));
  }));
  if(!open)diamond(p,0,-2,6,apricot,shell);
}

function beacon(p,s) {
  for(let j=-1;j<=1;j++) {
    const y=j*20;
    inset(p,-4,y-10,9,20,night); inset(p,-2,y-8,4,16,rust);
    inset(p,-2,y-8,2,15,gold); diamond(p,0,y,6,red,shell);
  }
  for(const side of [-1,1])diamond(p,0,side*32,7,red,s>.7?frost:gold);
  arrow(p,-11-Math.round((1-s)*6),0,1,gold);
}

// Separate, non-damaging follow-through: no new shape expands beyond the actual warning.
function spray(p,s,wall) {
  const cx=0, cy=wall?-52:-3;
  const speed=1-(1-s)**3;
  if(s<.24) {
    p.glow(cx,cy,21,gold,1-s*4);
    for(let j=0;j<7;j++) {
      const b=wall?Math.PI*(.43+.19*j):tau*j/7;
      const x=Math.cos(b),y=Math.sin(b),r=(14+48*speed)*(1-j%3*.17);
      p.poly([[-y*5,cy+x*5],[r*x,cy+r*y],[y*5,cy-x*5]],s<.10?frost:straw);
    }
  }
  for(let i=0;i<11;i++) {
    const d=i%2?1:-1, f=(i*13%11)/11, k=4+speed*(19+f*26),
      x=wall?-k*.6:k*d, y=wall?cy+k*d*.65-6*s:-10*s-f*5+4;
    const r=(4+(i%3)*2)*(.6+speed), alpha=(1-s)**1.5;
    p.disc(x,y,r,wine,.48*alpha); p.disc(x-1,y-2,r*.88,sample('g'),.76*alpha);
    p.disc(x-r*.4,y-r*.6,r*.55,shell,.66*alpha);
  }
  for(let i=0;i<14;i++) {
    const angle=(i*19%13)*Math.PI/13, d=i%2?1:-1;
    const lifetime=.52+((i*7)%10)*.05, u=s/lifetime;
    if(u>=1)continue;
    const vx=(wall?-1:d)*(19+i*3), vy=-(10+Math.sin(angle)*39);
    const x=Math.round(u*vx), y=Math.round(cy*(1-u)+4*vy*u*(1-u)+d*(i%5)*1.4);
    if(i%3===0 && u<.42) {
      p.line(x,y,x-vx*.1,y-(4*vy*(1-2*u)-cy)*.09,apricot);
      p.glow(x,y,6,gold,.38); inset(p,x-1,y-1,3,2,frost);
    }else {
      const w=(u>.78?1:2+(i%3)), h=u>.75?1:w-1;
      inset(p,x-w,y-h,2*w,2*h,night); inset(p,x-w,y-h,2*w-1,h,sample('T'));
      inset(p,x-w,y-h,w,1,s>0.3?sample('g'):shell);
    }
  }
}

function flight(p,s) {
  // Separate three feathered air streaks. The E2 stone is always a separate sprite.
  const slope=1.10-1.8*s;
  for(const [i,y] of [-6,1,6].entries()) {
    const len=Math.round((9+i%2*7+6*Math.sin(s*tau+i))*Math.min(1,s*5+.25));
    for(let j=0;j<len;j++) {
      const x=-8-j,v=Math.round(y+slope*(j+5));
      inset(p,x,v-1,1,3,wine);
      inset(p,x,v,1,1,i==1?straw:apricot);
    }
    p.glow(-8,y,6,gold,.36);
  }
}

function sound(p,s,source) {
  for(let layer=0;layer<3;layer++) {
    const u=(s-layer*.15)/.70;
    if(u<0||u>=1) continue;
    const k=1-(1-u)**2, rx=source?46+69*k:10+94*k,ry=source?38+47*k:6+33*k;
    const alpha=Math.min(1,3*(1-u));
    for(const [size,ink] of [[2,sea],[1,layer===1?sky:foam],[0,frost]]) for(let i=0;i<650;i++) {
      if((i+18*layer)%81>67)continue;
      const b=tau*i/650, x=Math.round(rx*Math.cos(b)),y=Math.round(ry*Math.sin(b));
      if(source && Math.abs(Math.cos(b))<.72)continue;
      inset(p,x-size,y-size,2*size+1,2*size+1,(ink&0xffffff)|(Math.round(255*alpha)<<24));
    }
    for(let i=0;i<6;i++) {
      const b=tau*i/6+layer*.11, x=Math.round(rx*Math.cos(b)),y=Math.round(ry*Math.sin(b));
      if(source && Math.abs(Math.cos(b))<.72)continue;
      p.glow(x,y,11,sky,.4*alpha);
      if(alpha>.42) diamond(p,x,y,4,sky,frost);
    }
  }
}

const effect=(ms,n,size,origin,anchor,draw)=>({ms,n,size,origin,anchor,draw});
export const effects={};
for(const [id,a] of Object.entries(attacks)) {
  const [x,y,r,b]=a.bounds;
  effects[id]=effect(a.warning,12,[r-x+12,b-y+12],[6-x,6-y],a.origin,
    (p,s,d)=>a.travel?rail(p,a,s,d):a.shape==='rect'?target(p,a,s):slam(p,a,s));
}
Object.assign(effects,{
  'break_window':effect(null,1,[48,48],[24,24],'crest',(p)=>seal(p,true)),
  'armor':effect(null,1,[48,48],[24,24],'crest',(p)=>seal(p,false)),
  'wall_target':effect(attacks.gate_wall_charge.warning,12,[64,92],[42,46],'wall, ChargeAxisY',beacon),
  'wall_crash':effect(400,12,[112,136],[88,110],'wall, event.Y',(p,s)=>spray(p,s,true)),
  'stone_dust':effect(300,9,[152,104],[76,74],'TargetX, TargetY',(p,s)=>spray(p,s,false)),
  'stone_flight':effect(300,12,[62,80],[44,40],'E2 airborne stone center',flight),
  'bell_source':effect(600,18,[272,208],[136,104],'597, 202 · S2',(p,s)=>sound(p,s,true)),
  'bell_break':effect(600,18,[248,112],[124,56],'event.X, event.Y',(p,s)=>sound(p,s,false)),
});
