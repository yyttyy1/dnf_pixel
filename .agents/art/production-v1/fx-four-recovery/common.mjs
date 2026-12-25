// Shared art tools, pixel coordinates relative to the actor foot root. No skeleton or actor layer.
import {hex} from '../../../skills/pixelfx/engine/src/core/index.js';
export const colors=['#152d52','#295692','#2685bf','#49c4ec','#9eebff','#e0f8ff','#ffffff'];
export const [ink,navy,blue,cyan,ice,silver,white]=colors.map(hex);
export const sat=x=>Math.min(1,Math.max(0,x));
export const ease=x=>1-(1-sat(x))**3;
export const lerp=(a,b,t)=>a+(b-a)*t;
export const pi=Math.PI;
export function metaFor(id,name,desc,size,origin,ms){
  return {name,desc,tags:['swordsman','M4',id],size,origin,duration:ms/1000,loop:false,fps:50,bg:'ground',options:{seed:411}};
}
// Painter.put normally uses ordered dithering. Here all exposed contours fade with real alpha instead.
const brushes=new WeakMap();
export function brush(p,dx=0,dy=0){
  let q=brushes.get(p);
  if(q){q.tx=p.toX(dx,dy);q.ty=p.toY(dx,dy);return q;}
  q=Object.create(p);brushes.set(p,q);
  q.tx=p.toX(dx,dy); q.ty=p.toY(dx,dy);
  q.put=q.blendPx;
  // Even-odd scanline fill for long thin ribbons without quadratic bounding-box work.
  q.poly=function(poly,c,a=1){
    if(a<.005)return;
    const y=poly.map(v=>v[1]); let from=Math.floor(Math.min(...y)), end=Math.ceil(Math.max(...y));
    for(let row=from;row<end;row++){
      const s=row+.5,xs=[];
      for(let i=0,j=poly.length-1;i<poly.length;j=i++){
        const u=poly[i],v=poly[j];
        if((u[1]>s)!==(v[1]>s))xs.push(u[0]+(v[0]-u[0])*(s-u[1])/(v[1]-u[1]));
      }
      xs.sort((a,b)=>a-b);
      for(let i=1;i<xs.length;i+=2)for(let x=Math.ceil(xs[i-1]-.5);x<xs[i]-.5;x++)this.blend(x,row,c,a);
    }
  };
  return q;
}
export function stroke(p,points,c,a=1){if(a<.008)return; for(let i=1;i<points.length;i++)p.line(...points[i-1],...points[i],c,a);}
export function arc(p,x,y,rx,ry,u,v,c,a,slant=0){
  if(a<.008||u>=v)return;
  let prev; const n=Math.max(6,Math.ceil((v-u)*13));
  for(let i=0;i<=n;i++){
    const t=lerp(u,v,i/n),xx=rx*Math.cos(t),pt=[x+xx,y+ry*Math.sin(t)+slant*xx];
    if(prev)p.line(...prev,...pt,c,a);prev=pt;
  }
}
export function gem(p,x,y,r,c,a=1){
  if(r<.8||a<.015)return;
  const h=Math.max(1,Math.round(r*.63));
  p.poly([[x-r,y],[x-1,y-1],[x,y-h],[x+1,y-1],[x+r,y],[x+1,y+1],[x,y+h],[x-1,y+1]],c,a);
  p.line(x-r,y,x+r,y,c,a*.65); p.line(x,y-h,x,y+h,c,a*.78);
  p.glow(x,y,r+4,cyan,.45*a);
}
// A seeded spray of tapering sparks; invoked only on a confirmed hit, never the base slash.
export function spray(p,x,y,t,life,count,seed,mode='side'){
  if(t<0||t>=life)return;
  const k=t/life, f=(1-k)**1.25;
  const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  if(k<.41){
    const h=1-k/.41;
    gem(p,x,y,Math.round((mode==='fall'?18:11)*h),white,h);
    p.glow(x,y,21,ice,.72*h);
  }
  for(let i=0;i<count;i++){
    const delay=random()*.15, lifetime=.55+random()*.45;
    const progress=(k-delay)/lifetime;
    const angle=mode==='fall'?-pi*(.08+.84*random()):(random()-.59)*2.6;
    const speed=(.42+random()*.58)*(mode==='fall'?54:31),vx=Math.cos(angle)*speed,vy=Math.sin(angle)*speed;
    if(progress<=0||progress>=1)continue;
    const pos=u=>[x+vx*u,y+vy*u+u*u*(mode==='fall'?33:13)];
    const [ex,ey]=pos(progress),[sx,sy]=pos(Math.max(0,progress-.2*(1-progress)));
    p.line(sx,sy,ex,ey,i%3?cyan:ice,f);
    p.blend(ex,ey,silver,Math.min(1,f*1.6));p.glow(ex,ey,3.3,blue,.7*f);
  }
}
