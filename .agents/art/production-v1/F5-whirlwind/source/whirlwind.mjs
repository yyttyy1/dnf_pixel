// F5 | Two opposed shears, rising from low to high. Painted around the foot root.
import {metaFor,brush,ink,navy,blue,cyan,ice,silver,white,arc,gem,spray,pi,ease,sat,lerp,stroke} from '../../fx-four-recovery/common.mjs';
export const meta=metaFor('whirlwind','双岚 · 旋风','两道长短不一的冰蓝风刃错层卷回，先低后高，原地连扫两次。',[224,128],[112,103],620);
export const keys=[0,50,90,120,150,170,190,210,230,250,270,290,310,330,350,370,390,410,430,450,474,498,526,555,592,620];
export const samples=[170,210,290,390,450];
export const cuts=[210,390];
export const hint='下环先卷，上环反切；每击前后各有刀锋，足心不移动。';
function shear(p,ms,second,rear){
  const t=ms-cuts[+second],duration=second?202:158;
  if(t< -76||t>=duration)return;
  const grow=sat(1+t/76), out=sat(t/duration),alpha=(1-out)**1.37*grow;
  const tilt=second?.172:-.122, spin=second?-1:1;
  const rx=(second?76:72)*(.48+.52*grow)+out*9,ry=second?14:11;
  const center=(second?-42:-31)+out*(second?-11:4);
  const head=(second?.06:.14)+pi*(rear?1:0)+out*.82;
  const length=(pi-.16)*(.32+.68*grow)*(1-.55*out);
  const bands=(u,s=0)=>{
    const theta=head+u*length;
    const mult=Math.pow(Math.sin(u*pi),.76)*(.49+.65*u)*(second?1.22:.95)*(1-.8*out);
    const x=spin*(rx-s*16*mult)*Math.cos(theta);
    const y=center+(ry-s*5*mult)*Math.sin(theta)+tilt*x-s*(rear?-3:3)*mult;
    return [x,y];
  };
  const slice=(lo,hi,r)=>Array.from({length:21},(_,i)=>bands(lerp(lo,hi,i/20),r));
  function strip(lo,hi,a,b,color,k){p.poly([...slice(lo,hi,a),...slice(lo,hi,b).reverse()],color,alpha*k);}
  strip(0,1,-.14,1.26,ink,.77);
  strip(0,1,-.05,1.07,navy,.97);strip(.038,.995,0,.7,blue,.96);
  strip(.07,.996,.02,.44,cyan,.98);strip(.24,.98,.03,.25,ice,1);
  if(t>=0&&t<36) strip(.42,.96,-.06,.17,white,1);
  stroke(p,slice(.21,.97,0),Math.abs(t)<22?white:silver,alpha);
  for(const [a,b,s] of [[.04,.41,-.46],[.6,.87,-.57],[.44,.79,1.7]])stroke(p,slice(a,b,s),s<0?ice:cyan,alpha*.57);
  const [x,y]=bands(.83,.08);
  p.glow(x,y,15,cyan,alpha*.56);
  if(t>=0&&t<55)gem(p,x,y,(second?9:7)*(1-t/55),white,alpha);
  for(let i=0;i<10;i++){
    const u=(i*.1618+.08)%1, s=-.62-(i%4)*.53;
    const [x,y]=bands(u,s); const dy=out*(5+i%5);
    p.line(x,y-dy,x-spin*(2+i%4),y-dy+1,i%2?cyan:ice,alpha*.61);
  }
}
function loop(p,ms,rear){
  if(ms<0||ms>=620)return;
  if(ms<173){
    const u=ease(ms/170),f=Math.sin(pi*ms/173);
    if(rear){for(let i=0;i<3;i++)arc(p,-5,-39,55-i*8,10+i*2,pi+u+i*.5,pi+u+i*.5+1.23,cyan,f*.74,.18);}
    else gem(p,-36-8*u,-46+6*u,4+f*3,ice,f);
  }
  shear(p,ms,false,rear);shear(p,ms,true,rear);
  if(rear&&ms>=160&&ms<580){
    for(let i=0;i<5;i++){
      const theta=ms*.007+i*1.27;
      arc(p,0,-3,48+i*4,6+i%3,theta,theta+.78,cyan,.5*Math.sin(pi*(ms-160)/420));
    }
  }
}
export const drawBack=(p,t)=>loop(brush(p),t*1000,true);
export const draw=(p,t)=>loop(brush(p),t*1000,false);
export function hit(p,t){const q=brush(p);for(let i=0;i<2;i++)spray(q,i?-63:60,i?-51:-38,t*1000-cuts[i],106,10,311+i);}
