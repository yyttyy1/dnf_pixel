// Original sword choreography for the DuskTown dojo. Place as src/fx/dnf/_blades.js.
import {ramp, TAU} from '../../core/index.js';

export const moves = ['斜斩','突刺','上挑','落斩','回环斩','横扫','震地','交叉斩','风刃飞行','月轮终结'];
const ice = ramp(['#303971','#3263bd','#42b7ff','#94f3ff','#e4faff','#ffffff']);
const jade = ramp(['#194468','#177ba4','#22ceb5','#92fff0','#dcfff9','#ffffff']);
const gold = ramp(['#652345','#ce4d43','#fc9739','#ffdd6b','#fff6c8','#ffffff']);
const moon = ramp(['#40247b','#6951db','#8c93ff','#e1baff','#fff2ff','#ffffff']);
const {sin,cos,PI} = Math;
const quad = (x,y,h,k,u,v) => t => [(1-t)**2*x+2*(1-t)*t*h+t*t*u,(1-t)**2*y+2*(1-t)*t*k+t*t*v];
const oval = (x,y,w,h,a,b,skew=0) => t => {
  const angle = a+(b-a)*t;
  return [x+w*cos(angle),y+h*sin(angle)+skew*cos(angle)];
};

// Knife ribbons. Sample cross-sections in screen pixels; dark back, bright bevel, white edge.
function stroke(p,C,path,a,b,width,heat,hand=1) {
  if(a>=b) return;
  const steps=Math.ceil((b-a)*280);
  for(let j=0;j<=steps;j++) {
    const u=j/steps, t=a+u*(b-a);
    const [x,y]=path(t), [xx,yy]=path(t+0.001);
    const len=Math.hypot(xx-x,yy-y)||1;
    const nx=(y-yy)*hand/len,ny=(xx-x)*hand/len;
    const w=width*Math.pow(sin(PI*u),0.78)*(0.65+u*0.65);
    for(let m=0;m<w;m+=0.68){
      const r=m/w;
      const tint=r<0.16?0:r<0.39?1:r<0.68?2:r<0.8?3:heat;
      p.px(x+nx*(m-w),y+ny*(m-w),C[Math.min(tint,heat)]);
    }
    p.px(x,y,C[heat]);
    if(j%12===0) p.glow(x,y,7,C[2],0.033*heat);
  }
}

function glint(p,C,x,y,h) {
  p.glow(x,y,h*1.45,C[2],0.68);
  for(const [xx,yy] of [[h,0],[-h,0],[0,h*0.82],[0,-h*0.82]]) {
    p.line(x,y,x+xx,y+yy,C[4]);
    p.tri(x-.16*yy,y+.16*xx,x+.16*yy,y-.16*xx,x+xx,y+yy,C[5]);
  }
}

function spray(p,C,f,theta,span,n=11) {
  for(let i=0;i<n;i++) {
    const index=(i*7)%n;
    const a=theta + (index/(n-1)-.5)*span;
    const r=4+((i*19)%13+14)*(1-Math.exp(-.5*f))*1.94;
    if(f>3+i%3) continue;
    const x=cos(a)*r,y=sin(a)*r+(f-2)**2*.7;
    const len=(6-f)*(.55+(i%3)*.43);
    p.line(x,y,x-cos(a)*len,y-sin(a)*len,C[f<4?4:2]);
    p.glow(x,y,3.5,C[2],.5);
  }
}

function paint(p,i,f) {
  const C=[ice,ice,jade,ice,jade,ice,gold,moon,jade,moon][i];
  const a=[0,0,.08,.28,.58,.81][f], b=[.32,.89,1,1,1,1][f];
  const h=[3,5,4,3,2,1][f], w=[.36,1,.94,.62,.37,.18][f];
  const edge=(path,width,hand=1,colors=C)=>stroke(p,colors,path,a,b,w*width,h,hand);
  switch(i) {
    case 0: // Dawn over the ridge
      edge(quad(-52,-38,9,1,41,42),14);
      edge(quad(-37,-40,20,-8,44,27),3);
      break;
    case 1: // Compressed air ahead of a lunging blade
      edge(quad(-58,2,17,-1,58,0),10,1);
      edge(quad(-58,2,17,-1,58,0),7,-1);
      for(const d of [-1,1]) edge(quad(-46,17*d,-33,8*d,28,4*d),3,d);
      if(f>0 && f<5) {
        const x=8*f;
        stroke(p,C,oval(x,0,6,18+f*3,-2,2),0,1,3*w,h);
      }
      break;
    case 2: // Hook from below
      edge(quad(-46,37,19,18,13,-54),16,1);
      edge(quad(-26,46,28,22,25,-36),4,1);
      break;
    case 3:
      edge(quad(-34,-49,9,-33,6,40),19);
      edge(quad(-7,-47,15,-31,15,29),4);
      if(f>=2) for(const d of [-1,1]) edge(quad(6,40,18*d,29,44*d,33),6,d);
      break;
    case 4:
      for(const q of [0,PI]) edge(oval(0,1,50,24,q,q+2.82,-15),9);
      edge(oval(0,1,41,16,1.75,6.78,-13),3);
      break;
    case 5:
      edge(quad(-54,17,20,-14,56,-2),14);
      edge(quad(-50,23,15,-6,51,8),4);
      edge(quad(-44,-6,14,-20,47,-10),2);
      break;
    case 6: {
      const s=[6,23,39,50,55,58][f];
      for(const q of [0,PI]) {
        const track=oval(0,19,s,s*.28,q,q+3.1);
        if(f<4) stroke(p,C,track,0,1,5*w,h);
        else for(const z of [.02,.23,.51,.82]) {
          stroke(p,C,track,z,z+.15-(f-4)*.09,5*w,h);
        }
      }
      for(const d of [1,-1]) {
        edge(quad(0,22,d*6,4,d*15,-40),12,d);
        edge(quad(0,22,d*10,15,d*37,-12),8,d);
      }
      break;
    }
    case 7:
      edge(quad(-41,-42,11,0,40,42),13);
      stroke(p,ice,quad(-34,46,-3,-2,47,-45),a*.8,Math.min(1,b-.08*(2-f)),w*12,h,-1);
      break;
    case 8: {
      const phase=TAU*f/6;
      const tip=8+2*cos(phase);
      stroke(p,C,quad(-32,-48,tip*2+32,0,-32,48),0,1,16+2*sin(phase),5,-1);
      for(let j=-1;j<=1;j++) {
        const x=-21+6*cos(phase+2*j), y=j*18;
        stroke(p,ice,quad(x-26,y,x,y*.8,1,y*.5),0,1,4+sin(phase+2*j),3);
        const k=(f+j*2+6)%6;
        glint(p,C,-5-k*8,y+(j||1)*k,3-k*.32);
      }
      return;
    }
    case 9:
      edge(oval(0,0,46,46,-2.95+f*.43,2.84+f*.43),14);
      edge(oval(0,0,52,52,-3.7+f*.43,1.12+f*.43),3,1,gold);
      edge(quad(-47,24,2,-1,45,-23),9,1,gold);
      for(let k=0;k<4;k++) {
        const r=k*PI/2+f*.47;
        glint(p,gold,46*cos(r),46*sin(r),w*6);
      }
      break;
  }
  if(f===1 || f===2) glint(p,C,0,0,(f===1?14:6)*(i===9?1.6:1));
  if(f>0) spray(p,i===9?gold:C,f,[.56,0,-1.37,.9,0,.24,-1.57,0,0,0][i],
    [2.56,1.46,2.2,3,5.8,2.2,3.2,5.9,0,6][i],i===9?19:11);
}

export function make(i) {
  const meta={name:moves[i],desc:`暮铃镇连段道场 · ${moves[i]} · 银蓝刃光与命中碎星`,tags:['sword','dojo'],
    size:[128,128],origin:[64,64],fps:20,duration:.3,loop:i===8,bg:'dark'};
  return {meta,draw(p,t){
    if(t>=meta.duration&&!meta.loop) return;
    paint(p,i,Math.floor(t*meta.fps+1e-6)%6);
  }};
}
