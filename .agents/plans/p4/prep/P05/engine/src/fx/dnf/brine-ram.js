import {fit} from '../../core/index.js';
import {spec,stroke,gleam,ease,sat} from './_estuary.js';

export const meta=spec('Brine ram','Hammer vent jets shear backwards in three broken wet pennants during the moving hitbox.',9,30);
export function draw(p,t,o) {
  if(t>=meta.duration-1e-8) return;
  const f=t/meta.duration, c=fit(o.palette,7);
  // The moving hammer's three rear vents are at x=-52, y=-55,-42,-30.
  for(let i=0;i<3;i++) {
    const geom=[[-53,-55,-18,72],[-55,-42,-1,95],[-52,-30,12,65]][i];
    const [x,y,d,l]=geom;
    const reach=(.25+.75*ease(3*f))*sat((1-f)*3.8)*(1-.07*Math.cos(19*f+i));
    const arc=k=>[x-k*l*reach,y+d*k*reach+Math.sin(k*8-19*f+2*i)*k*2];
    stroke(p,c,arc,k=>reach*(.8+.9*Math.sin(14*k-f*30+i)+3.3*(1-k)**.65),i===1?2:1);
    const flash=sat(1-2*f);
    gleam(p,c,x-3,y,(i===1?8:6)*flash);
    for(let j=0;j<5;j++) {
      const v=(f*(1.45+.14*i)+j*.21)%1;
      const [xx,yy]=arc(.13+.85*v);
      const dy=(j%2?-1:1)*(4+v*8);
      const length=Math.round((1-v)*reach*(j%2?17:9));
      if(length<1) continue;
      p.line(xx,yy+dy,xx+length,yy+dy-d*.04,c[j%2?4:3]);
      if(length>7) p.line(xx+2,yy+dy-1,xx+length*.55,yy+dy-1,c[5]);
    }
  }
}
