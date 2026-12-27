// Original four-outcome strip. 8 frames each: strike / clear / reverse / shatter.
import { hex, WHITE, TAU } from '../../core/index.js';

export const meta = {
  name: 'Court verdict', desc: 'Clock hands cross, a hollow dial dissipates, broken hours draw in, glass scatters.',
  tags: ['court', 'echo'], size: [192, 144], origin: [96, 96], duration: 1.6,
  loop: false, fps: 20, bg: 'dark', options: {seed: 4}
};
const colors = ['#ff5638', '#98bbff', '#42ffca', '#ffce58'].map(hex);
const ink = hex('#3d245b');

export function draw(p,t) {
  if (t >= meta.duration) return;
  const frame = Math.round(t * 20), mode = frame >> 3;
  if (mode > 3) return;
  const v = (frame % 8) / 8, a = 1 - v*v, u = 1 - (1-v)**3;
  const color = colors[mode];
  if (mode === 3) {
    for (let i=0;i<10;i++) {
      const angle = (i+.1)*TAU/10, d = (i%2 ? 53 : 32)*u + 10;
      const x = Math.cos(angle)*d, y = -25 + Math.sin(angle)*d*.76 + 48*v*(v-.6);
      const w = (4+3*Math.cos((i+v*5)*2))*a, h=(6+(i%3)*3)*a;
      p.glow(x,y,12,color,.5*a);
      p.poly([[x-w,y],[x+2,y-h],[x+w,y],[x-2,y+h]],color);
      p.line(x-w,y,x+2,y-h,WHITE);
    }
    return;
  }
  const r = mode === 2 ? 75 - 59*u : mode === 1 ? 42+37*u : 32+50*u;
  for (let i=0;i<12;i++) {
    const angle = TAU*i/12 + (mode === 2 ? -1 : 1)*u*.72;
    const pos = (d,l) => [Math.cos(angle+l)*d,Math.sin(angle+l)*d*.44];
    const [x,y] = pos(r,0), [x2,y2] = pos(r,mode===1 ? .38*(1-v) : .26);
    p.glow(x,y,10,color,.5*a);
    p.beam(x,y,x2,y2,4*a,ink);
    p.beam(x,y,x2,y2,2*a,color);
    p.beam(x,y,...pos(r-(i%3 ? 4 : 10)*a,0),2*a,WHITE);
  }
  if (mode === 1) return;
  const h = mode === 2 ? (1+Math.sin(v*Math.PI))*22*(v>.5 ? 2-2*v : 1) : 35 - v*19;
  const cy = mode === 2 ? -33*u : -17;
  p.glow(0,cy,h,color,.85*a);
  for (let k=0;k<4;k++) {
    const angle = TAU*k/4 + (mode===0 ? Math.PI/4 : 0);
    const x = h*Math.cos(angle), y = h*Math.sin(angle);
    p.tri(x,y+cy,-y*.27*a, x*.27*a+cy, y*.27*a,-x*.27*a+cy,color);
    p.beam(0,cy,x*.81,cy+y*.81,3*a,WHITE);
  }
}
