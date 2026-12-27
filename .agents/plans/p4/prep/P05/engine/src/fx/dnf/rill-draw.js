import {fit} from '../../core/index.js';
import {spec,current,shoal,stroke,pearl,gleam,sat} from './_estuary.js';

export const meta=spec('Rill draw','MP lost: twin violet siphons pull cold blue drops upward into the empty shell.',12,25,current);
export function draw(p,t,o) {
  if (t>=meta.duration-1e-8) return;
  const c=fit(o.palette,7), a=fit(shoal,7), f=t/meta.duration;
  // Curl around, not across, the swordsman's 69x134 silhouette.
  for (const s of [-1,1]) {
    function pull(v) {
      return [s*(34+15*Math.sin(4*v)+14*Math.sin(8*v-.5)+21*Math.sin(Math.PI*v)**2-35*v**7),-23-132*v];
    }
    const head=sat(.18+f*1.34+(s>0?-.08:0));
    const tail=sat((f-.1)*1.45+(s>0?-.09:0));
    if (head>tail) {
      stroke(p,c,k=>pull(tail+(head-tail)*k),k=>Math.sin(Math.PI*k)**.75*(1+Math.min(3,10*(head-tail))),f<.55?1:0);
      const [x,y]=pull(head);
      pearl(p,a,x,y,5*sat((head-tail)*6));
      gleam(p,a,x,y,5*sat(1-f));
    }
    for (let j=0;j<5;j++) {
      const v=(f-.048*j-(s<0?.034:0))*1.31;
      if (v<=0 || v>=1) continue;
      const [x,y]=pull(v);
      pearl(p,j%2?a:c,x+s*(7+j*3)*(1-v**6),y-4, (1+j%3)*Math.sin(Math.PI*v)**.4);
    }
  }
  if(f>.45) {
    const e=sat((f-.45)*5)*sat((1-f)*3.2);
    pearl(p,c,0,-154,9*e); gleam(p,a,0,-154,10*e);
    for(let i=-1;i<=1;i++) pearl(p,c,11*i,-151-66*(f-.56)+Math.abs(i)*10,2.3*e);
  }
}
