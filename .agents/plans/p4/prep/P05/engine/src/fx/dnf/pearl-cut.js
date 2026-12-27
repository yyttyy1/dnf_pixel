import {fit} from '../../core/index.js';
import {spec,stroke,gleam,ease,sat,pearl} from './_estuary.js';

export const meta=spec('Pearl cut','A palm of green surf folds past the outstretched claws and cracks into suspended pearl splinters.',6,30);
export function draw(p,t,o) {
  if(t>=meta.duration-1e-8) return;
  const f=t/meta.duration, c=fit(o.palette,7);
  // Crest tracks the palm at x=80..91. The wave travels no farther than the flash ellipse.
  for(let j=0;j<2;j++) {
    const head=.48+.52*ease(f*2.2), tail=sat((f-.26)*1.64);
    const arc=u=>[49+19*u+(43+20*ease(f*2))*Math.sin(2.75*u)-j*13,-104+87*u+j*6];
    if(head>tail) stroke(p,c,k=>arc(tail+(head-tail)*k),
      k=>Math.sin(Math.PI*k)**.68*(j?2:6.5)*sat((1-f)*2),j?1:2,144);
    if(!j) gleam(p,c,94+22*ease(f*2),-52,11*sat(1-2.9*f));
  }
  for(let i=0;i<16;i++) {
    const delay=(i%5)*.037, q=sat((f-delay)/(1-delay));
    if(q<=0) continue;
    const x=84+(24+(i*19)%35)*ease(q), y=-55+(i-8)*6*q-23*q+24*q*q;
    const r=1+i%4;
    pearl(p,c,x,y,r*sat((1-q)*2),i%4===3);
  }
}
