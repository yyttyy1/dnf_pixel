import { Contact, db, peak } from './foley.mjs';

// Each row is natural frequency (Hz), relative displacement, decay (ms).
const sole = [[107,.45,16],[158,.32,12],[231,.24,10],[378,.15,11],[524,.08,8]];
const hide = [[316,.19,12],[483,.16,8],[721,.12,9],[1192,.06,6]];
const paving = [[493,.19,9],[791,.17,7],[1078,.22,6],[1473,.18,4],[2542,.12,3.5],[3365,.09,3]];
const plank = [[132,.34,32],[244,.31,27],[377,.26,19],[590,.22,21],[949,.19,13],[1653,.09,9]];
const clasp = [[1957,.24,18],[3085,.38,15],[4182,.20,9],[4750,.19,23],[7069,.10,12]];

const styles = {
  // Flexible ankle boot; cushioned shoe; heavy leather and two loose fasteners.
  a:{pitch:1.35, weight:.58, edge:1.01, roll:53, toe:.62, swish:.28, drag:.62},
  b:{pitch:1.04, weight:.71, edge:.49, roll:74, toe:.82, swish:1, drag:1.16},
  c:{pitch:.81, weight:1.14, edge:.83, roll:46, toe:.54, swish:.47, drag:.83},
};

function surfaceHit(s, floor, t, strength, rate, duration, edge) {
  const {r}=s;
  if(floor==='stone') {
    // A thin hard outsole and several points of contact on uneven paving.
    s.modes(t,rate,strength*edge,.32,duration,paving,.08);
    s.grain(t,2330*rate,1.32,.125*strength*edge,.48,5*duration);
    s.grain(t+.2,5360*rate,1.3,.062*strength*edge,.26,3.8*duration);
    for(let n=0; n<4; ++n) {
      s.grain(t+r(1,14),r(1800,4900),1.95,r(.018,.049)*strength*edge,.32,r(.9,2.2));
    }
  } else if(floor==='wood') {
    // A board, an air cavity, and the smaller adjacent joist it strikes.
    s.modes(t,rate,.75*strength,.74,duration,plank);
    s.modes(t+r(7,14),rate*1.14,.35*strength,.48,.66*duration,plank,.06);
    s.grain(t+.7,335*rate,1.48,.135*strength,1.6,21*duration);
    s.grain(t,1320*rate,1.25,.18*strength*edge,.46,5*duration);
    s.grain(t+.8,4250*rate,1.02,.061*strength*edge,.5,4*duration);
  } else {
    // Dry soil compression plus many irregular, overlapping short grains.
    s.grain(t,234*rate,.95,.14*strength,3,22*duration);
    s.grain(t+.7,733*rate,.94,.083*strength,2,17*duration);
    for(let n=0; n<47; ++n) {
      const age=r()**1.4, grit=strength*(1-age*.72);
      s.grain(t+age*69*duration,r(560,3700),r(.7,2.8),grit*r(.025,.099),r(.19,1),r(.65,4));
    }
  }
}

function motion(s, design, floor, style, roll, run, pitch) {
  const {r}=s;
  // Tiny lateral sole scuff, then cloth rubbing as the other leg passes.
  const drag=style.drag*r(.54,1.31)*(floor==='dirt'?1.65:1);
  const t=roll*r(.72,1.14), len=run?12:25;
  s.grain(t,1350*pitch,1.24,.031*drag,6,len);
  s.grain(t+4,3590*pitch,1,.016*drag,9,len);
  const swish=style.swish*r(.67,1.21), speed=run?.46:1;
  const flick=r(108,189)*speed;
  s.grain(flick,716*pitch,.98,.032*swish,29*speed,48*speed);
  s.grain(flick+8,2907,1.3,.014*swish,21*speed,52*speed);
  for(let n=0; n<12; ++n) {
    s.grain(flick+r(4,85)*speed,r(900,4500),1.4,r(.003,.015)*swish,4,9*speed);
  }
  if(design==='c') {
    // One tongue flops against a buckle. Ring and rebound only on some steps.
    const contact=r(20,39)*(run?.69:1), force=r(.13,.31), size=r(.976,1.024);
    s.modes(contact,size,force,.47,1,clasp,.008);
    s.grain(contact,3580,1.4,force*.22,.34,4);
    if(r()<.72) {
      const rebound=contact+r(22,65)*(run?.65:1);
      s.modes(rebound,size*.83,.58*force,.36,.8,clasp,.008);
      s.grain(rebound,2860,1.6,force*.17,.46,3);
    }
  }
}

export function step(design,floor,gait,foot,take) {
  const run=gait==='run', near=foot==='R';
  const seed=0x327671a5+1030003*design.charCodeAt(0)+503*floor.charCodeAt(0)
    +5039*Number(run)+349*Number(near)+88817*take;
  const s=new Contact(seed,run?194:452), {r}=s;
  const style=styles[design], pitch=style.pitch*r(.94,1.07)*(near?.974:1.026);
  const edge=style.edge*r(.83,1.19), weight=style.weight*r(.93,1.07)*(run?1.14:1);
  const roll=style.roll*r(.82,1.18)*(run?.39:1), toe=style.toe*r(.68,1.18);
  const hard=floor==='stone'?1:floor==='wood'?.79:.4;
  const rate=r(.92,1.12)*(floor==='wood'?1:pitch**.4), duration=run?.81:1;
  const heel=r(.45,1.75);
  s.grain(0,2100*pitch,1.25,.048*edge,.45,2);
  surfaceHit(s,floor,heel,1,rate,duration,edge);
  surfaceHit(s,floor,heel+roll,toe,rate*1.07,duration*.8,edge*.77);
  s.modes(heel+.85,pitch,weight,2.7,duration,sole);
  s.modes(heel+.37,pitch,hard*(edge+.42),.86,duration,hide);
  s.grain(heel+1,172*pitch,1.36,.18*weight,2.5,21*duration);
  s.grain(heel,442*pitch,1.18,.10*weight,1.4,14*duration);
  s.modes(heel+roll,pitch*1.04,toe*weight,2,duration*.83,sole);
  s.grain(heel+roll,354*pitch,1,.15*toe,2.1,15*duration);
  motion(s,design,floor,style,roll,run,pitch);
  const pcm=s.finish(floor==='stone'?1:floor==='wood'?.65:.21);
  // Soften occasional high crest factors, retain distinct foot velocities.
  // Equal-peak A/B/C comparison: trim the broader, softer B transients on
  // hard surfaces without flattening the tail of its fabric rub.
  let shape=1.7;
  if(floor==='stone') shape=run ? {a:1.99,b:1.62,c:1.7}[design] : {a:2.04,b:1.39,c:1.95}[design];
  if(floor==='wood' && design==='b') shape=1.47;
  const drive=shape/peak(pcm), gain=db(-6+(near?.24:-.24)+r(-.72,.72))/Math.tanh(shape);
  return pcm.map(x=>gain*Math.tanh(drive*x));
}
