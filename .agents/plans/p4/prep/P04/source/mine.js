// Copper Rail / P04. Original pixel choreography. Rightward, native 32 PPU.
// Loaded as src/fx/dnf/_mine.js inside the private pixelfx renderer.
import { ramp } from '../../core/index.js';
const hot = ramp(['241a2d','832d32','de5734','ff963b','ffdc77','fffae4']);
const gem = ramp(['16192f','184352','137979','34d6b5','aeffe4','fffcef']);
const rock = ramp(['1e2037','3e3850','636073','9a8d8b','d4b589','fbe2a9']);
const ash = ramp(['352637','684552','945f52','c08562','f2b675','ffdf90']);
const mist = ramp(['383047','7a6072','b88c89','deafa1','ffdfbc','fff6dc']);
const {sin,cos,PI,round,min,max} = Math;
const cap = u=>max(0,min(1,u)), pop = u=>1-(1-cap(u))**3;
const seq = i => (((i+7)*823)%277)/277;

// A broken glint with yellow heat spilling a few cells past the sharp core.
function chip(p,x,y,dx,dy,w,c,k=1) {
  if(k<=0) return;
  const l=Math.hypot(dx,dy)||1, nx=dy/l*w, ny=-dx/l*w;
  p.poly([[x+dx,y+dy],[x+nx,y+ny],[x-dx*.24,y-dy*.24],[x-nx,y-ny]],c[2],k);
  p.line(x,y,x+.74*dx,y+.74*dy,c[3],k);
  p.line(x,y,x+.39*dx,y+.39*dy,c[4],k);
  p.dot(x,y,c[5],k);
  p.glow(x,y,w*2.1+2,c[3],.55*k);
}

// Five hand-set facets; turn and shrink each stone as it skips away.
function ore(p,x,y,r,a,c=rock) {
  if(r<.6) return;
  const dx=r*cos(a),dy=r*sin(a);
  function at(u,v) {return [round(x+u*dx-v*dy), round(y+.88*(u*dy+v*dx))];}
  const pts=[at(-1,-.2),at(-.4,-.96),at(.6,-.78),at(1,.25),at(.15,1),at(-.8,.6)];
  const inner=at(.1,.1);
  p.poly(pts,c[1]);
  p.poly([pts[0],pts[1],pts[2],inner],c[3]);
  p.poly([inner,pts[2],pts[3],pts[4]],c[2]);
  for(let j=0;j<6;j++) p.line(...pts[j],...pts[(j+1)%6],j===1?c[4]:c[0]);
  p.dot(...pts[1],c[5]);
}

// Native alpha scanlines. The rim is lit at the upper left; no dithered fog.
function puff(p,x,y,r,k,c) {
  if(k<=0||r<.6) return;
  x=round(x); y=round(y); r=round(r);
  for(let v=-r;v<=r;v++) {
    const span=round(Math.sqrt(r*r-v*v));
    for(let u=-span;u<=span;u++) {
      const a=u/r,b=v/r,lit=(a+.2)**2+(b+.49)**2;
      const col=lit<.18?4:a*a+(b+.34)**2<.58?3:a+b<.96?2:1;
      p.blend(x+u,y+v,c[col],k*(.46+col*.085));
    }
  }
  p.disc(x+.64*r,y-r*.47,.38*r,c[4],.46*k);
}

function shrapnel(p,x,y,t,count,span,height,scale) {
  for(let i=0;i<count;i++) {
    const u=cap((t-.09*seq(i*7))/(.69+seq(i*4)*.2)), b=(u-.76)/.24;
    const d=(i%2?1:-1)*span*(.42+.56*seq(i*6+1));
    const h=(.22+.78*seq(i*5+2))*height;
    const off = u<.76 ? h*4*u*(.76-u)/.5776 : h*.44*b*(1-b);
    const z=(seq(3*i)-.35)*15;
    if(u<=0||u>=1) continue;
    ore(p,x+(u+.08)*d,y+z*u-off,(1.6+seq(i*8)*4)*scale*cap((1-u)*5),i+u*7,i%4===1?gem:rock);
  }
}

// A paired throw of cinders at the rear axle, an air curl beyond the plough.
function cart(p,t) {
  const k = cap((1-t)*6);
  for(let j=0;j<6;j++) {
    const u=(t*2+j/6)%1;
    puff(p,-24-68*u,-4-14*u+sin(j*3)*4,3+8*u,k*(1-u*.84),ash);
  }
  for(let i=0;i<18;i++) {
    const u=(t*(1.6+seq(i*7)*1.9)+seq(i*3))%1;
    const span=35+seq(i*5)*52;
    const h=4+seq(i*11)*28;
    const x=-16-u*span,y=-2-4*h*u*(1-u);
    chip(p,x,y,5+13*(1-u),h*(1-2*u)*.62,1.2,hot,k*(1-u*.89));
  }
  for(let j=0;j<3;j++) {
    const u=(t*2+j/3)%1, x=40+10*u, y=-26+4*u;
    const a=k*(1-u);
    p.poly([[x-12,y-31],[x+1,y-19],[x+2,y+11],[x-10,y+23],[x-1,y+9],[x-2,y-15]],hot[3],a);
    p.line(x,y-14,x+1,y+6,hot[5],a);
    p.glow(x,y-2,8,hot[3],a*.57);
  }
}

// Emptying the winch: a small crescent of copper dust, not a second projectile.
function tip(p,t) {
  const k=cap((1-t)*3);
  for(let i=0;i<14;i++) {
    const r=42+6*seq(i*13), a=-1.5+(t*.83+i*.039)*1.28;
    const x=-4+r*cos(a),y=-43+r*sin(a);
    chip(p,x,y,-10*sin(a),10*cos(a),1.5,i%4?hot:gem,k*(.4+seq(i)*.5));
  }
  for(let i=0;i<9;i++) {
    const u=cap(t*1.1+seq(i*6)*.22);
    ore(p,11+u*(36+33*seq(i*4)),-79+18*u*u-u*32*seq(i*2),3.8*(1-u)+.5,u*4+i,i%2?rock:gem);
  }
}

// Dust skims along the floor in lobes; split the profile at the contact point.
function ground(p,x,y,t,width,height,c) {
  for(const s of [-1,1]) for(let j=0;j<6;j++) {
    const u=cap(t*(1+seq(j*3)*.21)-j*.018),r=height*(.36+.54*seq(j*7+s))*(.5+u);
    const px=x+s*width*(.2+j*.13)*pop(u*1.8), py=y-r*.4-11*u*u+sin(j*4+s)*4;
    if(u>0) puff(p,px,py,r,cap((1-u)*1.32),c);
  }
}
function flare(p,x,y,t,width,height,count,c) {
  for(let j=0;j<count;j++) {
    const a=(j+.22)/(count+.47)*PI,u=cap(t*(1+seq(j*3)*.5));
    const dx=cos(a)*(.52+seq(j*7)*.48)*width,dy=-sin(a)*(.32+.66*seq(j*9))*height;
    const v=.42*(1-u)**2;
    chip(p,x+dx*pop(u),y+dy*pop(u)+u*u*12,dx*v,dy*v,2.5-1.9*u,c,1-u);
  }
  p.glow(x,y,22,c[3],.62*cap(1-2*t));
}
function gravel(p,t) {
  ground(p,0,0,t,42,10,ash);
  shrapnel(p,0,0,t,15,56,34,1.05);
  flare(p,0,-2,t*1.55,40,39,13,hot);
  if(t<.2) {
    const r=cap(1-5*t);
    ore(p,0,-8,12*r,.3+t*3);
    ore(p,4,-10,6*r,-.8+t*4,gem);
    p.glow(4,-10,8,gem[3],.42*r);
  }
}

// The hammer shaft ends at facing * 97, while the lock sits at facing * 134.
function hammer(p,t) {
  const x=-37;
  ground(p,x,0,t,86,15,ash);
  for(const s of [-1,1]) {
    const u=pop(t*1.6),dx=s*(s<0?63:129);
    for(let i=0;i<4;i++) {
      const o=(i-1)*4, a=cap((.67-t)*2.4);
      chip(p,x+dx*(.22+u*.62)+o,o,dx*(.25-u*.43),o*.6,2,hot,a);
    }
  }
  shrapnel(p,x,0,t,20,74,46,.95);
  flare(p,x,-3,t*1.35,83,60,23,hot);
  if(t<.25) {
    const k=1-t*4;
    p.poly([[x-61,0],[x-26,-4],[x-48,-19],[x-9,-6],[x+17,-5],[x+46,-24],[x+33,-5],[x+81,1],[x,4]],hot[3],k);
    p.line(x-41,0,x+47,0,hot[5],k);
  }
}

// Steam is neutral even on a miss. Warm and high; no ground band or victory cue.
function steam(p,t) {
  for(let j=0;j<2;j++) {
    const x=j?-23:16, dx=j?-52:38;
    const y=-98, dy=j?-53:-59;
    for(let i=0;i<7;i++) {
      const u=cap(t*1.3-i*.084+.12), k=cap((1-t)*2.1);
      if(!u) continue;
      const py=y+dy*u, px=x+dx*u+sin(2*i+j)*u*9;
      puff(p,px,py,(4+10*u)*(.69+.38*seq(i*6)),k*(1-.42*u),mist);
    }
    for(let i=-2;i<=2;i++) {
      const k=cap((.72-t)*2),u=.56+t*.67;
      chip(p,x+2*i+(1-k)*dx*.7,y+(1-k)*dy*.7,(dx+i*11)*u*k,(dy+i*3)*u*k,3,mist,k);
    }
  }
}

// The copper pin breaks into two distinct eyelets on the selected switch only.
function pin(p,t) {
  flare(p,0,-8,t*1.2,47,62,16,gem);
  shrapnel(p,0,-3,t,12,53,51,.8);
  for(const s of [-1,1]) {
    const u=cap(t*1.13),x=s*(7+42*u),y=-8-(s<0?39:47)*4*u*(1-u);
    const a=s*(.52+u*4.6), r=cap((1-t)*4);
    const ax=cos(a)*9*r,ay=sin(a)*9*r;
    for(let i=0;i<3;i++) {
      const w=[7,5,2][i]*r, c=hot[[0,2,4][i]];
      p.beam(x-ax,y-ay,x+ax,y+ay,w,c);
      p.beam(x-ax*.84-ay*.57,y-ay*.84+ax*.57,x-ax*.84+ay*.57,y-ay*.84-ax*.57,w,c);
    }
    p.glow(x,y,10,hot[3],.34*r);
  }
}

// Cold blowback on WallStunned/mine.recoil only. Curl in, then shear outward.
function recoil(p,t) {
  const a=pop(t*3),b=cap((t-.23)/.77);
  // Feet +52 is hidden behind the bent chest. Route the return flash through
  // the uncovered rear valve, then split a crown above the collapsed stacks.
  const u=cap((t-.12)*1.73), s0=cap((1-t)*3);
  if(u>0) {
    const reach=pop(u), x=-41-26*reach, y=-85-21*reach;
    for(let i=0;i<8;i++) {
      const v=i/7, dx=(-32+14*v)*(1-u),dy=(-5-v*25)*(1-u);
      chip(p,x+v*14,y-7*v,dx,dy,3.4-1.8*u,gem,s0);
    }
    for(let i=0;i<9;i++) {
      const ang=i*.31+.13, px=x-43*cos(ang)*reach,py=y-41*sin(ang)*reach;
      const r=cap((1-u)*1.4)*(i%2?1.5:3.2);
      if(r<.5) continue;
      p.poly([[px-r,py],[px,py-r*1.8],[px+r,py],[px,py+r*1.8]],gem[3]);
      p.line(px,py-r,px,py+r,gem[5]);
      p.glow(px,py,r*3,gem[3],s0*.6);
    }
  }
  for(const s of [-1,1]) {
    for(let j=0;j<12;j++) {
      const v=j/12, x=s*(94-51*a+v*22+45*pop(b));
      const y=-52-v*34+33*v*v+sin(v*PI+.4)*9-37*b-26*a;
      const k=cap(1-b*1.4)*(1-.67*v);
      chip(p,x,y,s*(12-44*b),-13*v-17*b,2.3,gem,k);
    }
    if(b>0) {
      for(let j=0;j<5;j++) {
        const u=cap(b*(.82+seq(j*4)*.46));
        puff(p,s*(34+53*u+7*sin(j)),-40-15*seq(j*7)-32*u,5+7*u,cap(1-b)*.86,gem);
      }
    }
  }
  if(b>0) flare(p,0,-49,b,112,75,31,gem);
}
const draw = {cart,tip,ore:gravel,hammer,steam,pin,recoil};
export function paint(id,p,t,duration) {
  if(t<0||t>=duration-1e-6) return;
  draw[id](p,t/duration);
}
