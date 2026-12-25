// Original pixel artwork. Uses the project's MIT painter, no upstream slash geometry.
import { Rng, hex } from '../../../../skills/pixelfx/engine/src/core/index.js';

const [ink, ocean, cyan, ice, pearl, white] = ['183755','286394','46b6dd','a2eaf8','dff8ff','ffffff'].map(hex);
const ease = x => 1 - (1 - x) ** 3;
const sat = x => Math.max(0, Math.min(1, x));
const variants = [
  { width: 43, lift: 23, half: 6, bend: -18, ttl: 112, seeds: 10, seed: 413 },
  { width: 49, lift: 26, half: 8, bend: 21, ttl: 120, seeds: 12, seed: 527 },
  { width: 59, lift: 28, half: 9, bend: -9, ttl: 146, seeds: 17, seed: 619 },
];
export const waveTimes = [0, 8, 18, 28, 40, 53, 66, 82, 100, 112, 120, 132, 146];
export const waveSize = [152, 110], wavePivot = [76, 89];
export const chargeTimes = [0, 100, 116, 132, 149, 166, 181, 197, 212, 229, 246, 260];
export const chargeSize = [112, 110], chargePivot = [17, 89];

// Cross sections build a discrete beveled stroke. No stroke translates to the next phase.
function rim(g, u, span, opening) {
  const x = g.width * span * (2 * u - 1);
  const mid = -35 + g.bend * (2 * u - 1) - g.lift * Math.sin(u * Math.PI) * opening;
  const half = g.half * Math.sin(u * Math.PI) ** .85 * (.63 + .37 * u);
  return [x, mid, half];
}

function ribbon(p, g, span, opening, from, to, outer, inner, color, alpha) {
  if (to <= from || alpha < .015) return;
  const pts = Array.from({length: 17}, (_,i) => rim(g,from + (to - from) * i / 16,span,opening));
  const off = (s, [x,y,r]) => [x,y+r*s];
  p.poly(pts.map(pt=>off(outer,pt)).concat(pts.slice().reverse().map(pt=>off(inner,pt))),color,alpha);
}

function edge(p, g, span, opening, lo, hi, band, color, alpha) {
  if (hi <= lo || alpha < .02) return;
  let prev;
  for(let i=0;i<19;i++) {
    const t = lo + (hi-lo)*i/18;
    const [x,y,r] = rim(g,t,span,opening), at = [x,y+band*r];
    if (prev) p.line(...prev,...at,color,alpha);
    prev = at;
  }
}

function particles(g) {
  const r = new Rng(g.seed);
  return Array.from({length:g.seeds},(_,i)=>({u:r.range(.11,.89),delay:r.range(5,33),life:r.range(39,96),
    vx:r.range(-.22,.26), vy:r.range(-.24,.17), length:r.range(2,7), hot:i%4===0}));
}
const scattered = variants.map(particles);

function echo(p, g, ms, a) {
  const f = ease(sat(ms/110)), w = g.width*(.54+.4*f);
  for (let i=0;i<6;i++) {
    const u=(i+.35)/6, v=Math.min(.995,u+.09+.035*(1-f));
    const at = (t, up) => [-w + 2*w*t, (up?-1:1)*Math.sin(t*Math.PI)*(3+3*f)];
    p.line(...at(u,true),...at(v,true),ocean,a*(i%2===0?.6:.32));
    if (i%2===0) p.line(...at(u,false),...at(v,false),cyan,a*.58);
  }
}

export function wave(p, index, ms, layer, rev=3) {
  const g=variants[index];
  if(ms<0 || ms>=g.ttl) return;
  const v=ms/g.ttl, a=(1-v)**1.45, fire=ms<18, opening=.76+.24*ease(sat(ms/38));
  const span=(rev===1?.70:.80)+.20*ease(sat(ms/58));
  const lo=.01+.20*ease(v), hi=.99-.12*ease(v);
  if(layer==='back') {
    echo(p,g,ms,a*(rev===1?.54:.74));
    edge(p,g,span,opening,lo,.41,1.66,ocean,.85*a);
    edge(p,g,span,opening,.52,hi,1.60,cyan,.73*a);
    if(index===2) edge(p,g,span,opening,.32,.79,2.11,ice,.62*a);
    return;
  }
  if (v<.69) {
    ribbon(p,g,span,opening,lo,hi,-1.1,1.0,ink,a*.96);
    ribbon(p,g,span,opening,lo+.02,hi,-.86,.40,ocean,Math.min(1,a*1.12));
    ribbon(p,g,span,opening,lo+.08,hi-.025,-.65,-.04,cyan,Math.min(1,a*1.17));
  }
  if (v < .68) {
    edge(p,g,span,opening,lo+.06,hi-.04,-.88,ice,Math.min(1,a*1.6));
  } else {
    for(const [b,c] of [[.30,.42],[.50,.62],[.73,.82]]) {
      edge(p,g,span,opening,b,c,-.84,cyan,a*1.4);
    }
  }
  if(fire) {
    edge(p,g,span,opening,index===1?.19:.36,index===1?.68:.86,-1.00,white,.94);
    const tip = rim(g, index===1?.37:.66, span, opening);
    if(index===2) {
      edge(p,g,span,opening,.26,.70,1.40,pearl,rev===1?.64:.86);
      const [x,y,r]=tip;
      p.line(x-9,y-r,x+13,y-r,pearl,.63);
      p.line(x,y-r-5,x,y-r+4,ice,.73);
      p.px(x,y-r,white);
    }
  }
  if(rev>=2) for(const bit of scattered[index]) {
    const d=ms-bit.delay;
    if (d<0 || d>=bit.life) continue;
    const [sx,sy]=rim(g,bit.u,1,1);
    const x=sx+bit.vx*d, y=sy+bit.vy*d+.0012*d*d;
    const f=(1-d/bit.life)**1.3*a, h=bit.length*f;
    if(h>.45) p.line(x,y,x-bit.vx*h*4,y-bit.vy*h*4,bit.hot?ice:cyan,f*.82);
    if(bit.hot && d<18) p.blend(x,y,pearl,f*.8);
  }
  // Minimal negative space echo on the final release, added after the first scene read.
  if(rev>=3 && index===2) {
    const b=a*.78;
    p.line(-48,-21+5*v,-31+6*v,-25+4*v,ocean,b);
    p.line(25,-23+6*v,52,-26+4*v,cyan,b*.85);
    p.line(40,-17+4*v,57,-20+4*v,ocean,b*.75);
  }
}

export function charge(p, ms, layer, rev=3) {
  if(ms<100 || ms>=260) return;
  const v=sat((ms-100)/160), a=Math.min(1,v*2.1)*(1-.49*sat((ms-230)/30));
  // H7 preview tip is at +65, -57. No body art is baked into the effect.
  if(layer==='back') {
    for(let i=0;i<5;i++) {
      const u=sat(v*.86+i*.045), x=75+13*i/4-24*u, y=-46+i*4-21*u;
      p.line(x,y,x+3+i%3,y+1,ocean,a*(.52-i*.045));
    }
    return;
  }
  const w=rev===1?20:14;
  p.line(65-w*v,-57,66,-57,cyan,a*.73);
  p.line(62-5*v,-58,65,-58,ice,a*.81);
  if(ms>=197) {
    p.line(61,-57,70,-57,ice,a*.69);
    p.line(65,-60,65,-54,ice,a*.64);
    p.blend(65,-57,white,a*.90);
  }
}
