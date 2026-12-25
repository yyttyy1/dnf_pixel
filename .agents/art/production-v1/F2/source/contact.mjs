// F2 / Bell-yard contacts. Original animation plates; project-local pixelfx painter only.
import { readFileSync } from 'node:fs';
import { fit } from '../../../../skills/pixelfx/engine/src/core/index.js';

const h7 = new URL('../../../swordsman/2026-12-25/H7/', import.meta.url);
const scale = JSON.parse(readFileSync(new URL('scale.json', h7)));
const swatches = Object.fromEntries(readFileSync(new URL('palette.csv', h7), 'utf8')
  .trim().split(/\r?\n/).slice(1).map(row => row.split(',').slice(1, 3)));
const ramp = keys => keys.split(' ').map(k => swatches[k] ?? k);
const ice = ramp('J C V #8DDEFF #CEF7FF 5');
const fire = ramp('i m #DF464C #FF8054 #FFCA7B l');
const sun = ramp('H #98452C #ED8936 #FFCB54 #FFF3A6 W');
const ash = ramp('H T #96837E #C2A792 h l');
const mist = ramp('K M #5A9AAC #85DBC9 #D6F6D9 l');
const dusk = ramp('Z #77336E #D34572 #FF7977 #FFD48C l');
const q = Math.round, lim = x => Math.min(1, Math.max(0, x)), out = x => 1 - (1-lim(x)) ** 3;
const {cos, sin, PI} = Math;

// Flat pixel facets can be filled one row at a time. Only opaque inks use this path.
function facet(p,points,ink){
  let top=Infinity,end=-Infinity;
  for(const v of points){top=Math.min(top,v[1]);end=Math.max(end,v[1]);}
  const cuts=[];
  for(let y=Math.ceil(top-.5);y+.5<end;y++){
    cuts.length=0;
    let prev=points[points.length-1];
    for(const pt of points){
      if((pt[1]>y+.5)!==(prev[1]>y+.5)){
        const x=prev[0]+(pt[0]-prev[0])*(y+.5-prev[1])/(pt[1]-prev[1]);
        cuts.push(Math.ceil(x-.5));
      }
      prev=pt;
    }
    if(cuts.length===2){
      const l=Math.min(cuts[0],cuts[1]),r=Math.max(cuts[0],cuts[1]);
      for(let x=l;x<r;x++)p.px(x,y,ink);
    }else{
      cuts.sort((a,b)=>a-b);
      for(let i=0;i<cuts.length;i+=2)for(let x=cuts[i];x<cuts[i+1];x++)p.px(x,y,ink);
    }
  }
}

// 4-sided tapered streak with an unbroken dark keel, lit upper facet and short hot centre.
function spike(p, c, x, y, dx, dy, w, bright=5) {
  const len = Math.hypot(dx, dy);
  if (len < 1.3 || w < .8) return;
  const a = -dy/len, b = dx/len;
  const v = (u, z) => [x+dx*u+a*z, y+dy*u+b*z];
  facet(p,[v(-.08,0),v(.28,-w*.46-1),v(1,0),v(.25,w*.55+1)], c[0]);
  facet(p,[v(0,0),v(.26,-w*.42),v(.98,0),v(.26,w*.54)], c[2]);
  facet(p,[v(.03,0),v(.25,-w*.39),v(.93,0),v(.24,w*.19)], c[bright-1]);
  p.line(...v(.07,0),...v(.64,0),c[bright]);
  p.glow(...v(.21,0),w+2,c[3],.19);
}

function star(p, c, x, y, r, h=r) {
  if (r < 1) return;
  x=q(x); y=q(y); r=q(r); h=q(h);
  const pts=(a,b)=>[[0,-b],[.27*a,-.23*b],[a,0],[.26*a,.2*b],[0,b],[-.27*a,.23*b],[-a,0],[-.25*a,-.24*b]]
    .map(([u,v])=>[u+x+.5,v+y+.5]);
  facet(p,pts(r+1,h+1),c[0]); facet(p,pts(r,h),c[3]);
  facet(p,pts(.66*r,.75*h),c[5]); p.px(x,y,c[5]);
  p.glow(x,y,r*1.8,c[3],.34);
}

// Hand-picked fan velocities. Individual rise, delay, life and heat keep the debris off a ring.
function flecks(p,c,t,fan,gravity,ox=0,oy=0){
  fan.forEach(([dx,dy,delay,life,s],i)=>{
    const k=(t-delay)/life;
    if(k<0 || k>=1) return;
    const pt=u=>[ox+dx*(u*1.7-u*u*.7),oy+dy*(u*1.45-.45*u*u)+gravity*u*u];
    const [x,y]=pt(k), [lx,ly]=pt(Math.max(0,k-.23+.14*k));
    if(k<.55)spike(p,c,lx,ly,x-lx,y-ly,s*1.2, k>.32?4:5);
    const r=Math.max(1,q(s*(1-k*.73)));
    p.rect(x,y,r+1,r+1,c[0]); p.rect(x,y,r,r,c[k<.42?5:k<.79?4:3]);
    p.glow(x+.5,y+.5,r+3,c[3],.34*(1-k));
  });
}
const sparks=[[41,-34,0,.86,2],[49,-11,.1,.86,2],[21,-40,.12,.73,1.6],[34,4,0,.69,2],
  [-17,8,.15,.6,1],[-32,-15,.07,.77,2],[13,19,.1,.9,1.5],[22,-16,.28,.54,1.3],[-8,-31,.18,.57,1.4]];
function hit(p,c,t){
  const b=1-out(t*1.52);
  const rays=[[47,-9,6],[-29,5,5],[16,-33,5],[-8,23,3.5],[-18,-12,3],[24,15,4],[29,-25,3]];
  for(const [dx,dy,w] of rays)spike(p,c,dx*(1-b)*.46,dy*(1-b)*.46,dx*b,dy*b,w*Math.sqrt(b));
  star(p,c,0,0,9*b,11*b); flecks(p,c,t,sparks,17);
}

function hurt(p,c,t){
  // Staggered, ragged wedges point into the recoil; no blood or silhouette flash.
  const r=lim(1-t*1.8), k=out(t*1.56);
  for(const [x,y,l,h] of [[-9,-8,31,8],[-13,1,46,11],[-5,9,26,6]]){
    spike(p,c,x+12*k,y+6*k,r*l,-r*l*.31,r*h);
    spike(p,c,x+8*k,y+3*k,-.36*r*l,-.57*r*l,.62*r*h,4);
  }
  if(r>0)star(p,c,-5,0,6*r,15*r);
  flecks(p,c,t,[[37,-23,.02,.76,3],[29,1,.12,.88,3],[9,12,.11,.69,2],[-20,-22,.1,.55,2],
    [13,-35,.21,.68,2],[44,-10,.14,.74,2],[-28,-3,.08,.75,2]],21,-6,0);
}

function block(p,c,t){
  // One notched crescent hugs the guard side; the smaller rivet travels up it.
  const k=out(t*1.35), a=lim((1-t)*2.2), w=6*a;
  const r=32+12*k, cx=-32+3*k;
  const lo=-.95+.6*t*t, hi=.95-.72*t;
  const width=u=>Math.max(.6,Math.sin(u*PI)**.64*w);
  if(hi>lo){
    // Sample only the curved strip; never shade the rest of the circle.
    for(let y=-40;y<=40;y++){
      const yy=y+.5;
      const left=q(cx+Math.sqrt(Math.max(0,(r-w-1)**2-yy*yy)))-1;
      const right=q(cx+Math.sqrt(Math.max(0,(r+3)**2-yy*yy)))+1;
      for(let x=left;x<right;x++){
        const xx=x+.5-cx, d=Math.sqrt(xx*xx+yy*yy), ang=Math.atan2(yy,xx);
        if(ang<lo || ang>hi)continue;
        const band=width((ang-lo)/(hi-lo)), v=1+(d-r)/band;
        if(d<=r+3 && d>=r+3-1.4*a && ang>=lo+.13 && ang<=hi-.13)p.px(x,y,c[3]);
        else if(v>=0 && v<=1)p.px(x,y,v>.64?c[4]:v>.32?c[2]:c[1]);
        else if(d<=r+1 && d>=r-band-1)p.px(x,y,c[0]);
      }
    }
    const ang=.33-t*1.18;
    star(p,c,cx+(r-2)*cos(ang),(r-2)*sin(ang),4*a,6*a);
  }
  star(p,c,r+cx,0,9*lim(1-t*2.1),13*lim(1-t*2.1));
  flecks(p,c,t,[[39,-13,0,.69,2],[32,-35,.04,.75,2],[30,11,.08,.85,2],[20,-42,.16,.73,1.4],[18,22,.15,.85,1.6]],13);
}

function perfect(p,c,t){
  // Double lozenge opens around a long silver-gold pin; four clipped corners break away.
  const k=out(t*1.6), fade=lim((1-t)*2.5), b=lim(1-t*1.6);
  for(const s of [-1,1])for(const d of [-1,1]){
    const x=(9+12*k)*s, y=(16+16*k)*d;
    const a=.03+.38*(1-fade), z=1-a;
    const wing=(m,n,color,w)=>p.beam(x*(1-m),y*m,x*(1-n),y*n,w,color);
    wing(a,z,c[0],4*fade); wing(a,z,c[3],2.4*fade); wing(a,.52,c[5],1.2*fade);
    if(b>.16)p.line(s*13*k,0,0,d*19*k,c[4]);
  }
  for(const [x,y] of [[-1,0],[1,0],[0,1],[0,-1]]){
    const u=out(t*1.4); star(p,c,x*(18+16*u),y*(26+17*u),4*fade,5*fade);
  }
  star(p,c,0,0,21*b,38*b);
  flecks(p,c,t,[[32,-34,.04,.89,2],[46,-3,.13,.87,1.7],[35,20,.16,.76,2],[-26,-27,.12,.59,1.5],[-31,14,.08,.7,1.3]],9);
}

// An intact iron lock vs. the same lock torn apart. Both read without hue.
function lock(p,c,s,x,y,b,open){
  const shape=(pts,col)=>facet(p,pts.map(([a,z])=>[x+a*s*b,y+z*b]),c[col]);
  shape([[0,-17],[6,-16],[15,-12],[15,3],[11,10],[0,19],[-1,17],[-1,-16]],0);
  shape([[0,-15],[5,-14],[13,-10],[13,3],[10,8],[0,16]],1);
  shape([[1,-14],[5,-13],[12,-10],[12,3],[9,8],[1,14]],2);
  shape([[1,-14],[5,-13],[12,-10],[8,-7],[1,-9]],4);
  shape([[3,-8],[9,-6],[9,3],[7,6],[3,9]],0);
  shape([[4,-6],[7,-5],[7,2],[4,5]],1);
  shape([[11,-8],[12,-9],[12,1],[11,3]],5);
  if(open)shape([[-1,-15],[3,-8],[-2,-2],[2,1],[-1,11],[-3,8],[0,2],[-4,0],[0,-8]],4);
}
function repel(p,c,t){
  const x=7-6*sin(t*PI*4)*lim(1-2*t), b=lim(3*(1-t));
  for(const s of [-1,1])lock(p,c,s,x,0,b,false);
  for(const s of [-1,1])spike(p,c,x-4,-2,-24*lim(1-2*t),s*16*lim(1-2*t),5*(1-t));
  flecks(p,c,t,[[-29,-37,0,.73,2],[-46,-17,.13,.78,2],[-37,2,.11,.89,2],[-17,7,.24,.63,2]],24,-2,0);
}
function interrupt(p,c,t){
  const k=out(t), fade=lim((1-t)*2.8);
  for(const s of [-1,1])lock(p,c,s,s*(3+22*k),s*-10*k+t*t*20,fade,true);
  for(const s of [-1,1])spike(p,c,0,0,s*18*(1-t*1.5),-s*35*(1-t*1.5),9*lim(1-t*1.75));
  star(p,c,0,0,12*lim(1-t*2),7*lim(1-t*2));
  flecks(p,c,t,[[33,-23,0,.85,2],[42,4,.05,.95,3],[-23,-29,.16,.73,2],[-43,-9,.04,.87,3],[-31,9,.06,.79,2],[10,-42,.15,.76,2]],26);
}

function stun(p,c,t){
  const fade=lim((1-t)*4), orbit=28+3*sin(PI*t*2);
  for(let i=0;i<3;i++){
    const angle=2*PI*(i/3+t*1.26)+.32;
    const pos=a=>[q(orbit*cos(a)),q(sin(a)*7-.12*orbit*cos(a)-t*6)];
    const [x,y]=pos(angle);
    for(let j=1;j<15*fade;j++){
      const [u,v]=pos(angle-j*.066);
      p.rect(u,v,3,2,c[0]); p.rect(u,v,2,1,c[j<8?4:2]);
    }
    const r=(6+2.5*sin(angle))*fade;
    star(p,c,x,y,r,1.18*r);
  }
}

function vanish(p,c,t){
  // Hanging motes rise off a collapsing central filament, faceted husks fall separately.
  const k=out(t*1.4), r=lim(1-t*2.4);
  for(let i=0;i<23;i++){
    const a=(i*37%29)/29, b=(i*43%31)/31, h=(i*17%23)/23;
    const u=lim((t-.15*h)/(.75+.22*a)), s=i%2?1:-1;
    const x=s*(2+(5+24*a)*k+4*sin(5*u+b*PI));
    const y=-34-b*23+u*(i%3===0?52*u:-46*h);
    const size=(2+3*b)*(1-u);
    if(i%4===1)star(p,c,x,y,size,size*1.4);
    else if(size>.55){
      const w=Math.max(1,q(size*(.8+.43*sin(u*11+a*5))));
      p.rect(x,y,w+1,q(size)+1,c[0]);p.rect(x,y,w,q(size),c[2]);
      p.rect(x,y,w,1,c[4]);p.glow(x,y,size*2.4,c[3],.18);
    }
  }
  if(t<.98){
    const last=lim((1-t)*2.5);
    star(p,c,13*k,-40-44*t,5*last,7*last);
  }
  for(const s of [-1,1])spike(p,c,0,-39,s*19*r,-32*r,6*r);
  star(p,c,0,-39,8*r,21*r);
}

function phase(p,c,t){
  // A twin crenellated arch climbing outwards. Never draws an attack radius.
  const k=out(t*1.6), fade=lim((1-t)*2.6);
  for(const s of [-1,1]){
    const x=s*(17+18*k);
    for(let i=0;i<3;i++){
      const y=19-i*16-25*k, w=11*fade;
      const pts=[[0,0],[-6,-9],[0,-6],[11,-19],[9,-6],[5,-2],[5,5]];
      const poly=(scale,col)=>facet(p,pts.map(([a,b])=>[x+s*a*w/11*scale,y+b*fade*scale]),c[col]);
      poly(1.12,0);poly(1,2);poly(.72,4);
    }
    spike(p,c,x,25-6*k,0,-65*fade,5*fade,4);
    star(p,c,x,-37*k,6*fade,13*fade);
  }
  flecks(p,c,t,[[19,-48,0,.84,2],[-15,-52,.12,.87,2],[-45,-38,0,.93,2],[49,-42,.11,.86,2]],-3,0,10);
}

function dust(p,c,t,landing){
  const k=out(t), a=lim((1-t)*1.6);
  for(const s of [-1,1]){
    const reach=landing?43:s<0?28:19;
    const spread=landing?[[.34,0,3],[.57,-2,3.3],[.76,-3,5.1],[.87,-6,4.7],[1,-4,3.4],[1.1,-9,1.6]]
                         :[[.24,0,2],[.55,-3,4],[.65,-8,4.2],[.82,-11,3],[.85,-17,2.3]];
    for(const [f,h,w] of spread){
      const x=q(s*(6+reach*f*k));
      const y=q(1+k*(h+sin(s+h)*2)-5*t);
      const r=w*a;
      const puff=(dx,dy,m,col,o)=>p.disc(q(x+dx),q(y+dy),m*r,c[col],a*o);
      puff(0,1,1.16,0,.6); puff(0,0,1,2,.74);
      puff(-s*r*.8,-r*.2,.74,3,.76); puff(-.27*r,-.44*r,.68,4,.8);
      p.blend(x,y-q(r),c[5],a);
    }
    for(let i=0;i<reach && a>.04;i++){
      const u=i/reach;
      const x=s*(6+i*k), y=q((landing?2:-2)*k-1-(landing?3:9)*u*u*k);
      const alpha=a*lim(2*(1-t-u*.32))*lim(4*(u+.2-t));
      p.blend(x,y+2,c[0],alpha*.49);p.blend(x,y+1,c[2],alpha*.72);p.blend(x,y,c[4],alpha*.87);
    }
    for(let i=0;i<5;i++){
      const x=s*(6+(reach+3-i*3)*k), y=-2-(i+2)*3*sin(t*PI)+i%2*4;
      p.blend(x,y,c[5],a); p.blend(x,y+1,c[0],a);
    }
  }
}

// Offsets are display fallbacks from ground, in screen pixels. Nominal frame counts
// describe only the one-shot sprite playback, never a combat or animation timer.
const chest=q(scale.screen_3d.Chest[1]-scale.target_contact_R[1]);
const grip=scale.guard[1]-scale.target_contact_R[1];
const guard=scale.guard[0]-scale.canvas_anchor[0];
const design=[
  ['hit','命中','Hit',hit,ice,6,25,64,[40,grip],'skill / facing'],
  ['hurt','受击','PlayerHurt',hurt,fire,7,25,64,[0,chest],'knockback / jump height'],
  ['block','普通挡','Blocked',block,ice,7,25,64,[guard,grip],'facing'],
  ['perfect','精准挡','PerfectBlocked',perfect,sun,9,25,64,[guard,grip],'facing'],
  ['repel','破势失败','BreakFailed',repel,fire,8,25,64,[42,grip],'facing'],
  ['interrupt','打断','Interrupted',interrupt,sun,9,25,64,[0,-40],'target chest'],
  ['stun','撞晕','WallStunned',stun,sun,14,20,64,[0,-101],'source crown'],
  ['vanish','消亡','EnemyDied',vanish,mist,12,20,112,[0,0],'death ground'],
  ['phase','转阶段','EnteredPhase',phase,dusk,12,20,64,[0,-46],'source chest'],
  ['launch','起跳尘','IsJumping:rise',(p,c,t)=>dust(p,c,t,false),ash,6,25,104,[0,0],'takeoff ground / facing'],
  ['land','落地尘','IsJumping:fall',(p,c,t)=>dust(p,c,t,true),ash,7,25,104,[0,0],'landing ground']
];
export const clips=design.map(([id,name,trigger,paint,palette,n,fps,y,offset,anchor])=>{
  const meta={name,desc:anchor,tags:['contact','one-shot'],size:[128,128],origin:[64,y],
    duration:n/fps,loop:false,fps,bg:'dark',options:{palette,seed:1}};
  return {id,trigger,n,ppu:scale.ppu,offset,anchor,meta,draw(p,t,o){
    if(t<0 || t+1e-9>=meta.duration)return;
    paint(p,fit(o.palette,6),t/meta.duration);
  }};
});
