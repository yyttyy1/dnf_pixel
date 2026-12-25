// F8 | Keep the earlier original studio wave profile. Correct its coordinates: wave() already
// draws around y=-35...-60 plus a ground echo at y=0. Offset from the feet exactly once.
import {wave,charge} from './edge-storm.mjs';
import {metaFor,brush,blue,cyan,ice,silver,white,stroke,gem,spray} from '../../fx-four-recovery/common.mjs';
export const meta=metaFor('edge-storm','递锋 · 刃风','三道高低交替的银色锋线，分三次切开空气；后一道从更远的落点展开。',[256,128],[17,105],860);
export const cuts=[260,420,580],offsets=[64,112,160],life=[112,120,146];
export const keys=[...new Set([0,66,116,149,181,197,220,240,...cuts.flatMap((at,i)=>[0,18,38,60,80,100,120,132,life[i]].filter(d=>d<=life[i]).map(d=>at+d)),400,550,620,755,805,860])].sort((a,b)=>a-b);
export const samples=[197,260,420,580,640];
export const hint='三道原地展开的折弧，右上、右下、宽平；间隔允许转向，前一刃先消退。';
function render(p,t,layer){
  const ms=t*1000;
  if(ms<0||ms>=860)return;
  if(ms<260){charge(brush(p),ms,layer,3);return;}
  for(let i=0;i<3;i++){
    const elapsed=ms-cuts[i];if(elapsed<0||elapsed>=life[i])continue;
    const q=brush(p,offsets[i],0);
    wave(q,i,elapsed,layer,3);
    const u=elapsed/life[i],a=(1-u)**1.37;
    if(layer==='front'){
      // Put the lens glint on the drawn bevel rather than floating above it.
      const sample=i===1?.37:.66, width=[43,49,59][i], opening=.76+.24*(1-(1-Math.min(1,elapsed/38))**3);
      const span=.8+.2*(1-(1-Math.min(1,elapsed/58))**3);
      const x=width*span*(sample*2-1);
      const y=-35+[-18,21,-9][i]*(sample*2-1)-[23,26,28][i]*Math.sin(sample*Math.PI)*opening-[6,8,9][i]*(Math.sin(sample*Math.PI)**.85)*(.63+.37*sample);
      if(elapsed<38)gem(q,x,y,5+(i===2?4:1),silver,a*.94);
      q.glow(x,y,14,cyan,a*.58);
      if(i===2){
        // The third plane shears into two short diamond shoulders, with a hollow centre.
        for(const s of [-1,1]){
          const reach=s*(48+11*u), lift=s*7;
          q.poly([[reach,-32-lift],[s*29,-47-lift],[s*13,-47-lift],[s*27,-43-lift]],blue,a*.8);
          stroke(q,[[s*16,-48-lift],[s*29,-47-lift],[reach,-32-lift]],ice,a);
          q.line(s*27,-48-lift,s*39,-41-lift,elapsed<18?white:cyan,a);
          q.glow(s*34,-43-lift,9,cyan,.44*a);
        }
      }
    }else{
      const s=i===1?-1:1;
      for(let j=0;j<3;j++){
        const x=s*(j*19-22),y=-32+5*j;
        stroke(q,[[x-s*13,y+6],[x+s*3,y+2],[x+s*17,y-8]],j===0?ice:blue,.76*a);
      }
    }
  }
}
export const drawBack=(p,t)=>render(p,t,'back');
export const draw=(p,t)=>render(p,t,'front');
export function hit(p,t){for(let i=0;i<3;i++)spray(brush(p),offsets[i],-37,t*1000-cuts[i],life[i],10+3*i,311+i*56);}
