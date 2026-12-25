// F7 | Distant vertical fold: a high wedge fans into two flanking ridges at +116.
import {metaFor,brush,ink,navy,blue,cyan,ice,silver,white,arc,gem,spray,pi,ease,sat,stroke} from '../../fx-four-recovery/common.mjs';
export const meta=metaFor('skyfall','沉星 · 天落','隔位一道向内翻折的垂直锋面，在地平化开两侧水晶刃片与压缩波。',[224,192],[27,165],760);
export const keys=[0,64,114,162,202,240,270,296,320,340,360,380,400,420,440,460,480,500,520,545,570,600,636,672,710,740,760];
export const samples=[240,400,440,500,600];
export const cuts=[440];
export const hint='近身留空；点位在前方 116 px，440 ms 隔位落地，角色不升空。';
export function drawBack(p,t){
  const q=brush(p,116,0), ms=t*1000;
  if(ms<0||ms>=737)return;
  const settle=ease(ms/390),release=ease((ms-440)/240),a=Math.sin(pi*sat(ms/880))*(1-release);
  for(let i=0;i<6;i++){
    const u=i*pi/3+ms*.003;
    arc(q,0,-4,41-24*settle+40*release,7-4*settle+8*release,u,u+.76,i%2?blue:ice,a*.79);
  }
  if(ms<440){
    const v=sat(ms/440),up=-64-60*settle;
    for(let i=0;i<9;i++){
      const s=i%2?-1:1,k=(v*1.7+i*.377)%1, x=s*(1-k)*(10+2*i), y=-12+k*up;
      q.line(x,y,x+s*2,y+4+i%3,i%2?blue:cyan,a*.65);q.glow(x,y,4,cyan,a*.27);
    }
    gem(q,6,up,3+9*v,ice,a);
    for(let s of [-1,1])stroke(q,[[s*19+6,up-7],[s*12+6,up+6],[6,up+12]],cyan,a*.84);
  }else{
    const u=(ms-440)/297;
    for(let i=0;i<7;i++){
      const s=i%2?1:-1, x=s*(9+i*2+(12+2*i)*ease(u)),y=-6-i%4*2-15*u*(1-u);
      q.disc(x,y,(6+i%3)*(1+u*.55),navy,.38*(1-u)**2);q.disc(x,y-2,4+i%3,blue,.24*(1-u)**2);
    }
    for(const s of [-1,1]){
      const x=s*(21+36*ease(u));
      stroke(q,[[0,-6],[x*.34,-4],[x*.5,-7],[x*.65,-4],[x,-2]],cyan,(1-u)**2);
    }
  }
}
export function draw(p,t){
  const ms=t*1000;
  if(ms<255||ms>=730)return;
  const q=brush(p,116,0),v=sat((ms-360)/80),u=sat((ms-440)/290),hot=ms>=440&&ms<478;
  const depth=-118+113*v*v*v, top=-132+87*ease(u),a=sat((ms-250)/110)*(1-sat(u*1.6))**1.48;
  const edge=(scale,c,intensity)=>{
    const w=scale*(3+8*v)*(1-u),h=depth-top;
    q.poly([[0,depth],[-w,top+h*.37],[7-w*.62,top-7],[6,top+9],[12+w*.71,top-16],[w*.68+4,top+h*.54]],c,a*intensity);
  };
  if(a>.01){
    edge(1.46,ink,.92);edge(1.18,navy,.94);edge(.9,blue,.98);edge(.62,cyan,1);edge(.3,ice,1);
    stroke(q,[[12,top-8],[1,top+(depth-top)*.5],[0,depth]],hot?white:silver,a);
    if(hot)q.poly([[-2,depth-2],[-4,top+41],[2,top+10],[3,top+67],[0,depth]],white,a);
    q.glowLine(4,top,0,depth,11,cyan,.5*a);
    if(ms>=420&&ms<572){
      // Narrow split and angular shoulder retain a cold edge against bright rooms.
      const foot=depth-14,mid=(foot+top)*.5;
      q.poly([[-7,mid-5],[-4,mid+9],[-9,mid+24],[-12,mid-3]],navy,.95*a);
      stroke(q,[[-11,mid-3],[-6,mid+10],[-9,mid+24]],cyan,a);
      q.poly([[10,mid-13],[19,mid-32],[10,mid+18],[5,mid+32]],navy,.9*a);
      stroke(q,[[5,mid+32],[10,mid+13],[19,mid-32]],ice,.92*a);
    }
    for(let i=0;i<6;i++){
      const s=i%2?-1:1, x=s*(11+(i%3)*5),y=top+9+i*9;
      q.line(x+6,y,x,Math.max(y+3,depth-i*15),i%2?cyan:ice,a*.74);
    }
  }
  if(ms<440)return;
  const f=(1-u)**1.7;
  for(let i=0;i<8;i++){
    const s=i%2?1:-1,x=s*(6+4*i+14*ease(u)),y=-5+2*(i%3),h=(i<2?40:23-i)*(1-u)*(i%2?.85:1.2);
    const e=x+s*(8+3*i),c=[x,y],tip=[e,y-h],mid=[x+s*8,y-h*.31];
    q.poly([c,[x+s*2,y-h*.53],tip,mid],i%2?navy:blue,f);
    q.poly([c,tip,mid],cyan,f*.75);stroke(q,[c,tip],hot?white:ice,f);
    q.glow(...tip,6,cyan,.5*f);
  }
  for(let i=0;i<3;i++){
    const x=23+29*ease(u)+i*5,theta=u*1.4+i;
    arc(q,0,-4,x,x*.135,theta,theta+1.7,i===0?ice:cyan,f);
    arc(q,0,-4,x,x*.135,theta+pi,theta+pi+1.7,i===0?ice:cyan,f);
  }
  gem(q,0,-7,22*f,hot?white:ice,f);q.glow(0,-8,27,blue,.61*f);
}
export function hit(p,t){spray(brush(p),116,-28,t*1000-440,194,19,471,'fall');}
