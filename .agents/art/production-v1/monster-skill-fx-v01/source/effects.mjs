// 暮铃山道 · 原创、右向、毫秒、屏幕 Y 向下。图内不含预警、角色与判定。
import {hex} from '../../../../skills/pixelfx/engine/src/core/index.js';
const [ink,soil,clay,brick,red,gold,cream,white,jade,mint,ice,violet,rose,pink,slate,ash]=
  '291834 6d3a47 a96a49 9c3040 fb5a2b ffaa32 ffe489 fffff4 147985 27e4c6 bffff3 813059 ef4166 ffae91 644556 f8ce8c'.split(' ').map(s=>hex('#'+s));
const brass=[brick,red,gold,cream], ore=[jade,mint,ice,white], coral=[violet,rose,red,pink];
const tau=Math.PI*2, {sin,cos}=Math;
// Unrotated sprite space. Fill long, thin ribbons one scan line at a time.
function fill(p,pts,color){
  let rows=new Map();
  for(let i=0;i<pts.length;i++){
    const [x,y]=pts[i],[x2,y2]=pts[(i+1)%pts.length];
    for(let j=Math.ceil(Math.min(y,y2)-.5);j<Math.max(y,y2)-.5;j++){
      if(!rows.has(j))rows.set(j,[]);
      rows.get(j).push(Math.ceil(x+(j+.5-y)*(x2-x)/(y2-y)-.5));
    }
  }
  for(const [y,xs] of rows){xs.sort((a,b)=>a-b);for(let i=0;i+1<xs.length;i+=2)p.rect(xs[i],y,xs[i+1]-xs[i],1,color);}
}
const ease=u=>1-(1-u)**3;
export const clips={};
function clip(id,title,ms,n,size,origin,layer,anchor,draw){
  clips[id]={title,ms,n,size,origin,layer,anchor,draw:(p,u)=>{if(u>=0&&u<1)draw(p,u);}};
}
// Tapered joints: hard facets and a one-pixel rim, no alpha dither.
function dart(p,x,y,dx,dy,r,pal=brass){
  const d=Math.hypot(dx,dy)||1,s=-dy/d*r,t=dx/d*r;
  p.tri(x-s,y-t,x+s,y+t,x+dx,y+dy,pal[0]);
  p.tri(x-.6*s,y-.6*t,x+s,y+t,x+dx,y+dy,pal[2]);
  p.line(x,y,x+.72*dx,y+.72*dy,pal[3]);
}
function star(p,x,y,r,pal=brass){
  p.glow(x,y,1.8*r,pal[1],.86);
  for(const s of [-1,1]){
    dart(p,x,y,s*r,0,.24*r,pal);dart(p,x,y,0,1.3*s*r,.19*r,pal);
  }
  p.rect(x-1,y-1,3,3,white);
}
function chip(p,x,y,r,a,pal=brass){
  const d=(i,s=1)=>[x+cos(a+i)*r*s,y+sin(a+i)*r*s];
  const pts=[d(0,1.5),d(1.5,.88),d(3.4,1.1),d(4.6,.95)];
  p.poly(pts,pal[1]);p.poly([pts[2],pts[3],pts[0],[x,y]],pal[2]);
  p.polyline([...pts,pts[0]],ink);p.line(...pts[3],...pts[0],pal[3]);
}
function fan(p,u,n,reach,height,pal=brass,side=0){
  for(let j=0;j<n;j++){
    const t=(u-((j*5)%7)/55)/(1-((j*5)%7)/55); if(t<0)continue;
    const dir=side||(j%2?1:-1),d=.42+.58*((j*13)%11)/10;
    const x=dir*(6+reach*d*t),y=-height*(.34+.66*((j*7+1)%13)/12)*4*t*(1-t)-8;
    const r=(1-.9*t)*(2+j%5);
    if(j%3)chip(p,x,y,r,2.7*j+6*t,pal);
    else dart(p,x,y,-dir*d*17*(1-t),12*(1-2*t)*(1-t),r*.55,pal);
  }
}
function band(p,x,y,r,ry,a,b,w,pal){
  const points=[],inner=[];
  for(let i=0;i<=24;i++){
    const k=i/24,th=a+(b-a)*k,s=w*Math.sin(Math.PI*k)**.72;
    points.push([x+cos(th)*r,y+sin(th)*ry]);
    inner.push([x+cos(th)*(r-s),y+sin(th)*(ry-s)]);
  }
  fill(p,[...points,...inner.reverse()],pal[2]);p.polyline(inner,pal[0]);p.polyline(points,pal[3]);
}
function drawIn(p,u,n,r,pal){
  for(let i=0;i<n;i++){
    const a=tau*i/n+u*.68, f=(u*1.5+i*.37)%1,d=13+r*(1-f)**2;
    const x=cos(a)*d,y=sin(a)*d;
    dart(p,x,y,cos(a)*9,sin(a)*9,1+2*f,pal);p.glow(x,y,6,pal[1],.5);
  }
}
clip('flint','扣盔 · 擦火',360,11,[100,100],[50,50],'front','brow_tip',(p,u)=>{
  drawIn(p,u,5,23,brass);
  const k=2+u*u*9;
  star(p,0,0,k);dart(p,-2,1,-12-36*u,-2,k*.28);
});
clip('quartz','取石 · 翠晶合拢',360,11,[96,96],[48,48],'front','stone center',(p,u)=>{
  const r=26-12*ease(u);
  for(let j=0;j<3;j++){
    const a=j*tau/3+u*2.4;band(p,0,0,r,r,a,a+1.4,2+u*2,ore);
    chip(p,cos(a)*r,sin(a)*r,3.4,a,ore);
  }
  star(p,7,-7,2+u*u*6,ore);
});
clip('cast','抛腕 · 瓷片飞离',190,7,[112,108],[77,54],'front','fixed release S',(p,u)=>{
  for(let i=0;i<2;i++)band(p,-32,14,32+10*ease(u)+i*6,32+i*8,3.98+u*1.7,5.95+u*.58,5*(1-u),ore);
  for(let j=0;j<6;j++)chip(p,-8-(18+6*j)*u,(j-2.5)*(4+9*u),3.3*(1-u),u*6+j,ore);
});
// The three rushes share no ground stroke. Read one short pennant, two brass wakes or three torn ribbons.
for(const [id,title,count,height,len,pal] of [
  ['pennant','巡山 · 跃火短尾',1,55,90,brass],['braid','竖盾 · 双股铜流',2,88,136,brass],['shred','横盾 · 裂帛三道',3,76,166,coral]
])clip(id,title,500,15,[208,152],[188,142],'back','enemy feet',(p,u)=>{
  for(let i=0;i<count;i++){
    const torn=count===3;
    const head=-16, y=-height+24*i, length=len*((torn?[.75,.93,.62][i]:.75)+(torn?.07:.2)*sin(17*u+i*3));
    const path=(k,off)=>[head-k*length,y+off*(1-k)-k*(torn?[25,9,-2][i]:12)+sin(k*7-16*u+i)*k*7];
    const row=off=>Array.from({length:22},(_,j)=>path(j/21,off));
    const cut=torn?13+Math.round(sin(18*u+i*2)*3):22;
    const ribbon=(a,b,c)=>{
      fill(p,[...row(a).slice(0,cut),...row(b).slice(0,cut+2).reverse()],c);
      if(torn)fill(p,[...row(a).slice(cut+2),...row(b).slice(cut+3).reverse()],c);
    };
    ribbon(-10,11,pal[0]);ribbon(-7,8,pal[1]);ribbon(-5,3,pal[2]);p.polyline(row(-5).slice(0,cut),pal[3]);
    for(let j=0;j<4;j++){
      const k=(u*2+j/4+i*.33)%1;
      const x=-(25+len*.7*k),v=y+(j%2?-1:1)*(9+j*2)-k*20;
      dart(p,x,v,-(10+j*4),-1,1.8,pal);p.glow(x,v,7,pal[1],.55);
    }
  }
  for(let j=0;j<9;j++){
    const t=(j*.29+u*2)%1,x=-20-t*len*.78,y=-10-(9+j%3*6)*4*t*(1-t);
    p.disc(x,y,4+4*sin(t*3),j%2?clay:ash,.36*(1-t));
    if(j%2)chip(p,x,y-6,2.7*(1-t),j+t*5,pal);
  }
});
for(const [id,title,ms,n,sides,pal] of [['latch','竖盾 · 铜闩合扣',480,15,2,brass],['crown','抬盾 · 方印蓄落',330,10,4,brass],['split','横盾 · 赤锁破缝',400,12,3,coral]]){
  clip(id,title,ms,n,[132,132],[66,66],'front','shield grip',(p,u)=>{
    const r=44-20*ease(u),a0=(1-u)*.65;
    for(let j=0;j<sides;j++){
      const a=a0+tau*j/sides,x=cos(a)*r,y=sin(a)*r;
      band(p,0,0,r,r,a-.75,a+.75,3+u*3,pal);
      chip(p,x,y,5,a,pal);p.glow(x,y,10,pal[1],.64);
      dart(p,.32*x,.32*y,x*.5,y*.5,3,pal);
    }
    if(id==='split')p.polyline([[-17,-12],[-4,2],[1,-2],[13,7],[24,4]],white);
    star(p,0,0,2+u**3*13,pal);
  });
}
clip('drop','落盾 · 坠金',90,4,[128,160],[64,134],'back','shield grip',(p,u)=>{
  for(let j=0;j<6;j++){
    const x=12*j-22;dart(p,x,12,7,-(41+j%3*21+34*u),j%2?6:3);p.glow(x,0,17,gold,.5);
  }
});
clip('brake','收步 · 铲尘',330,10,[144,76],[94,66],'back','end feet',(p,u)=>{
  for(let j=0;j<10;j++){
    const x=-20-6*j*ease(u),y=-12-(j%3+1)*10*u;
    p.disc(x,y,4+6*sin(u*3.14),j%2?ash:clay,.45*(1-u));
    if(j%3)chip(p,x,y-11*sin(u*3),3*(1-u),u*6+j,[soil,slate,clay,ash]);
  }
});
clip('geode','落石 · 矿脉崩开',300,10,[152,102],[76,88],'front','locked Target',(p,u)=>{
  fan(p,u,13,57,52,ore);
  for(const s of [-1,1]){
    if(u<.42)dart(p,s*4,-7,s*(12+u*57),-31*(1-u),6*(1-u),ore);
    star(p,s*(9+u*29),-10-18*sin(3*u),6*(1-u),ore);
  }
});
clip('fault','镇门 · 熔金裂隙',420,14,[192,112],[96,56],'ground','locked Target',(p,u)=>{
  for(let j=0;j<9;j++){
    const a=tau*j/9,r=(61+(j%3)*8)*(.2+.8*ease(Math.min(1,u*3)));
    let x=11*cos(a),y=12*sin(a);
    for(let i=1;i<6;i++){
      const v=a+sin(6*j+i*3.8)*.16,d=11+(r-11)*i/5,h=cos(v)*d,k=sin(v)*(6+d*.42);
      if(i>Math.floor(5*u*u)){
        p.line(x,y+1,h,k+1,soil);p.line(x,y-1,h,k-1,brick);p.line(x,y,h,k,u<.18?cream:u<.55?gold:clay);
        if(u<.42)p.glow(h,k,7,gold,.54);
      }
      x=h;y=k;
    }
  }
});
clip('anvil','镇门 · 石笋迸落',340,12,[206,138],[103,126],'front','locked Target',(p,u)=>{
  for(const side of [-1,1]){
    for(let j=0;j<4;j++){
      const x=side*(20+14*j), h=(1-u)**2*[25,58,91,45][j];
      if(u<.66)dart(p,x,-10,side*12,-h,8*(1-u));
    }
    star(p,side*(46+28*u),-21,11*(1-u));
  }
  fan(p,u,21,81,78);
});
clip('recoil','撞墙 · 赤铜倒飞',430,14,[158,162],[132,96],'front','wall -52y',(p,u)=>{
  for(let j=0;j<5;j++){
    const a=1.98+.54*j,k=1-u;
    if(u<.38)dart(p,-3,0,cos(a)*82*k,sin(a)*58*k,9*k,coral);
  }
  fan(p,u,15,115,74,coral,-1);
  if(u<.5)star(p,0,0,12*(1-u),coral);
});
clip('giddy','撞晕 · 散铃',1400,34,[120,64],[60,32],'front','boss feet -142y',(p,u)=>{
  for(let j=0;j<3;j++){
    const a=j*tau/3+u*tau*1.6,r=37*(1-u**5),x=r*cos(a),y=sin(a)*11+sin(19*u+j)*3;
    band(p,0,0,r,10,a-.8,a-.18,2,brass);
    const k=(5+sin(a))*(1-u**4);
    chip(p,x,y,k,a);p.glow(x,y,10,gold,.62);star(p,x+5,y-3,k*.7);
  }
});
clip('strike','受击 · 热铆星',180,7,[110,106],[55,53],'front','hurt position -56y',(p,u)=>{
  for(let j=0;j<8;j++){
    const a=j*tau/8+.26,d=5+31*ease(u),r=(j%2?14:23)*(1-u);
    dart(p,d*cos(a),d*sin(a),-r*cos(a),-r*sin(a),4*(1-u));
    p.glow(d*cos(a),d*sin(a),7,gold,.44);
  }
  if(u<.55)star(p,0,0,17*(1-u));
});
clip('guard','正挡 · 返青弧',210,8,[104,126],[52,63],'front','guard position -56y',(p,u)=>{
  band(p,12,0,29+u*8,39+u*9,1.88+u*.45,4.42-u*.44,8*(1-u),ore);
  star(p,-18,0,12*(1-u),ore);
});
clip('broken','破势 · 断扣',330,11,[154,124],[77,66],'front','enemy chest',(p,u)=>{
  for(const side of [-1,1]){
    const x=side*(3+34*ease(u)),y=5+19*u*u-14*sin(u*3),r=16*(1-u*u);
    const points=[[0,-1],[1,0],[0,1],[.12,.23],[-.25,.04],[.15,-.26],[0,-1]].map(([a,b])=>[x+a*r*side,y+b*r]);
    p.poly(points,soil);p.polyline(points,cream);p.glow(x,y,13,gold,.33);
    for(let j=0;j<4;j++)chip(p,x+side*(7+j*5)*u,y-(3+j*9)*sin(3*u),4*(1-u),u+j);
  }
  if(u<.44){dart(p,-22,32,44,-64,5,ore);star(p,0,0,12*(1-u),ore);}
});
