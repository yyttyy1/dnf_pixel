import {fit} from '../../core/index.js';
import {spec,gate,brass,stroke,gleam,ease,sat,pearl} from './_estuary.js';

export const meta=spec('Lock reverse','The two brass teeth of the sluice snap apart, trailing jade water back over the crown.',15,25,gate);
export function draw(p,t,o) {
  if (t>=meta.duration-1e-8) return;
  const c=fit(o.palette,7), b=fit(brass,7), f=t/meta.duration;
  for(const s of [-1,1]) {
    const j=s<0?.028:0, h=ease((f-j)*2.8);
    const curve=k=>[s*(88+34*Math.sin(3.26*k)-85*k**4),-57-90*k-34*Math.sin(k*2)];
    const tail=sat((f-.26)*1.7);
    if(tail<h+.2) {
      stroke(p,c,k=>curve(tail+(1-tail)*k*(.22+.78*h)),
        k=>Math.sin(Math.PI*k)**.7*6*sat((.86-f)*2.6),f<.3?2:1,166);
    }
    // Broken fretwork opens outwards in discrete teeth, a matching pair, not a HUD symbol.
    for(let n=0;n<3;n++) {
      const t0=sat(f*1.48-n*.08), q=ease(t0);
      const x=92+30*q-16*n+9*n*q, y=-80-27*n-24*q+40*t0*t0;
      const z=sat((.76-f)*2.8);
      if(z>0) {
        const points=[[0,8],[8,4],[8,-8],[-1,-4],[-6,4],[-1,0],[-1,5],[-6,11]];
        const rot=-.8+.36*n+2*q, a=Math.sin(rot), d=Math.cos(rot);
        const pt=(u,v)=>[s*(x+z*(u*d-v*a)),y+z*(v*d+u*a)];
        const tooth=points.map(([u,v])=>pt(u,v));
        p.poly(tooth,b[2]); p.polyline([...tooth,tooth[0]],b[4]);
        p.line(...pt(5,2),...pt(5,-5),b[f<.2?6:5]);
        p.glow(s*x,y,9,c[3],.27);
      }
    }
    for (let i=0;i<11;i++) {
      const u=sat((f-j-.016*i)*1.14);
      if(u<=0 || u>=1) continue;
      const x=s*(59+(44+(i*13)%48)*ease(u));
      const y=-89-(i%4)*10-(90+(i*7)%40)*u+126*u*u;
      pearl(p,i%3?c:b,x,y,(2+i%3)*sat((1-u)*2),i%2);
    }
    gleam(p,c,s*105,-105,11*sat(1-4*f));
  }
  const pop=sat((f-.18)*6)*sat((.68-f)*3);
  pearl(p,b,0,-166,8*pop); gleam(p,c,0,-166,14*pop);
}
