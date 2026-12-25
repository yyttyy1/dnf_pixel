// F6 | Pinched facets spring open toward the short riposte. No shield and no auto-trigger.
import {metaFor,brush,ink,navy,blue,cyan,ice,silver,white,gem,spray,ease,sat,stroke} from '../../fx-four-recovery/common.mjs';
export const meta=metaFor('parry','折光 · 招架','双瓣晶片贴合，瞬间沿一点弹开射出一束短刺，尾光断开消失。',[160,128],[42,105],300);
export const keys=[0,20,40,55,70,85,100,120,140,155,170,190,210,232,258,280,300];
export const samples=[40,85,100,140,210];
export const cuts=[100];
export const hint='正面精准挡、回风守完整结束后 [0,300) 有效 ms 内手动发动，100 ms 只有一次短刺。';
export function drawBack(p,t){
  const q=brush(p),ms=t*1000;
  if(ms<0||ms>=223)return;
  const a=Math.min(1,.25+ms/50)*(1-sat((ms-100)/123))**1.3;
  const x=20+20*ease(ms/90)+13*sat((ms-100)/123), y=-43;
  for(const s of [-1,1]){
    const h=19-11*ease(ms/68)+19*ease((ms-78)/61),gap=1+9*(1-ease(ms/68))+9*ease((ms-100)/75);
    const point=(u,v)=>[x+u,y+s*(gap+v)+u*.16];
    const arr=[point(-14,h*.72),point(0,0),point(10,h*.9),point(-1,h*.52)];
    q.poly(arr,navy,a*.62);q.poly([arr[0],arr[1],arr[3]],cyan,a*.86);
    stroke(q,arr.slice(0,3),ice,a);stroke(q,[point(-13,h*.96),point(-7,h*.65)],blue,a);
    q.glow(...arr[1],9,blue,a*.46);
  }
  if(ms<96)gem(q,x,y,3+ms/20,ice,a);
}
export function draw(p,t){
  const q=brush(p),ms=t*1000;
  if(ms<54||ms>=279)return;
  const k=ease((ms-70)/30), f=(1-sat((ms-100)/147))**1.46, hot=ms>=100&&ms<120;
  const length=16+56*k,left=10+sat((ms-105)/104)*55,tip=10+length+sat((ms-100)/86)*3;
  function pt(x,y){return [x,-46+(x-20)*.235+y];}
  if(ms<207){
    const a=Math.min(1,(ms-54)/32)*f;
    function blade(w,c,b){q.poly([pt(left,0),pt(left+(tip-left)*.6,-w),pt(tip,0),pt(left+(tip-left)*.39,w*.67)],c,a*b);}
    blade(8,ink,.92);blade(6,blue,.98);blade(4,cyan,1);blade(2,hot?white:silver,1);
    q.line(...pt(left-2,0),...pt(tip,0),hot?white:ice,a);
    q.glowLine(...pt(left,0),...pt(tip,0),9,cyan,a*.46);
    for(const s of [-1,1]){
      q.line(...pt(left-12,s*8),...pt(tip-14,s*3),blue,a*.75);
      q.line(...pt(left+7,s*7),...pt(tip-7,s*2),ice,a*.88);
    }
    if(hot)q.line(...pt(tip-19,-1),...pt(tip+1,0),white,1);
  }
  if(ms>=100){
    const u=(ms-100)/179;
    for(let i=0;i<6;i++){
      const x=28+i*8+21*u,y=(i%2?1:-1)*(3+u*(i%3+2)*5),s=2.8*(1-u);
      q.poly([pt(x-s,y),pt(x,y-1),pt(x+s,y),pt(x,y+1)],i%2?silver:cyan,.85*(1-u));
    }
  }
}
export function hit(p,t){spray(brush(p),77,-33,t*1000-100,127,17,99);}
