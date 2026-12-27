// J12: a pair of forked breakers split apart at the point of impact.
import { fit, clamp, WHITE } from '../../core/index.js';

export const meta = {
  name: 'Twin breakers', desc: 'A low jet opens like two sluice gates, leaving a brief white wake.',
  tags: ['water', 'impact'], size: [192, 96], origin: [96, 78],
  duration: 0.6, fps: 20, loop: false, bg: 'ground',
  options: { palette: ['#15324e','#146091','#2fa9d9','#7ffff0','#ebfffc'], seed: 3 },
};

export function draw(p, t, o) {
  const u = t / meta.duration;
  if (u >= 1) return;
  const c = fit(o.palette, 5);
  const lift = 1 - (1-clamp((u+.03)*3)) ** 3;
  const fall = 1 - clamp((u-.19)*1.9);
  const fade = 1-clamp((u-.52)*2.1);
  const radius = 9 + 74 * (1-(1-u)**2);
  for (let side of [-1, 1]) {
    for (let i=0; i<3; i++) {
      const foot = 5 + u * 43 + 8*i;
      const h = lift * fall * [29,55,37][i] * (side===1 ? 1 : .88);
      const tip = foot + lift * [8,22,30][i];
      if (h < 2) continue;
      const crest = [[foot-10,0],[foot-2,-h*.24],[tip-12,-h*.79],[tip-5,-h],[tip+3,-h],[tip+6,-h+4],
        [tip+2,-h+3],[tip-4,-h*.73],[foot+5,-h*.21],[foot+15,0]];
      const path = crest.map(([x,y])=>[side*x,y]);
      p.poly(path,c[1],.86);
      p.polyline(path,c[0]);
      p.poly(path.slice(0,5).concat([[side*(tip-6),-h*.78],[side*(foot+1),-h*.17]]),c[2]);
      p.polyline(path.slice(0,6),c[3]);
      p.polyline(path.slice(2,5),WHITE);
      p.line(side*(tip-8),-h+6,side*(tip-4),-h+2,c[4]);
      p.glow(side*tip,-h,8,c[3],.4*fall);
    }
    for (let j=0;j<8;j++) {
      const v=(u-.014*j)/(1-.045*j);
      if (v<0 || v>=1) continue;
      const x=side*(11+(42+(j*11)%32)*v), y=-4*v*(1-v)*(18+((j*29+side*7+9)%51));
      const len=(3-j%3)*(1-2*v);
      p.line(x-side*2,y+len*2,x,y,c[2],fade);
      p.ellipse(x,y,1+(j%2),2,c[3],fade);
      p.blend(x,y-1,WHITE,fade);
    }
    for(let i=0;i<2;i++) {
      const r=radius-10*i;
      if(r<2) continue;
      for(let x=0;x<r;x++) {
        if((x+4*i+Math.floor(u*67))%23<4) continue;
        const y=.13*Math.sqrt(r*r-x*x) - 2*i;
        p.blend(x*side,y+1,c[1],fade);
        p.blend(x*side,y,i ? c[2] : c[4],fade);
      }
    }
  }
  const hit=clamp(1-u*4);
  if (hit > 0) {
    p.glow(0,-5,36,c[3],hit);
    p.ellipse(0,-4,26*hit,6*hit,c[4],hit);
    for(let i=-3;i<=3;i++) {
      const x=(i*10-2)*hit;
      const y=-(i===0 ? 33 : (Math.abs(i)%2===1 ? 22 : 8))*hit;
      p.tri(x*.45-6,-4,x,y,x*.45+5,-4,WHITE,hit);
      p.glow(x,y,8,c[3],.65*hit);
    }
  }
}
