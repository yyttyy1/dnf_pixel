// 暮铃镇 · M4 / score, synthesis and offline master. No samples, packages or network.
import fs from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
const root = fileURLToPath(new URL('.', import.meta.url));
const rate = 48000, tau = Math.PI * 2;
const table = Float64Array.from({length:65537}, (_,j)=>Math.sin(tau * j/65536));
function s(c){ const p=c*65536, k=Math.floor(p), j=k&65535; return table[j]+(p-k)*(table[j+1]-table[j]); }
function rng(seed){ return ()=> {seed ^= seed<<13; seed ^= seed>>>17; seed ^= seed<<5; return (seed>>>0)/2147483648-1;}; }
const clamp=(x,lo=0,hi=1)=>Math.max(lo,Math.min(x,hi));
function ease(x){x=clamp(x);return x*x*(3-2*x);}
function key(note){
  if(typeof note==='number') return note;
  if(/^\d+$/.test(note)) return Number(note);
  const [,n,a,o]=/^([A-G])([#b]?)(\d)$/.exec(note);
  return 12*(1+Number(o))+{C:0,D:2,E:4,F:5,G:7,A:9,B:11}[n]+(a==='#'?1:a==='b'?-1:0);
}

function synth(voice,f,d,rnd){
  const phi=rnd(), flutter=4.7+.42*rnd(), a=1+.002*rnd();
  let low=0, slow=0;
  function breath(){ low+=.29*(rnd()-low); slow+=.062*(low-slow); return low-slow; }
  switch(voice){
    case 'wood': case 'citrine': {
      // Nylon and a shorter, harder thumb pluck. The pick and higher modes die first.
      const hard=voice==='citrine', b=hard?1.1:.65, k=(hard?3.55:1.65)+f*.001;
      return [hard?.13:.27,t=>{
        const ph=f*t+.016*(1-Math.exp(-90*t)), e=Math.exp(-t*k);
        return ease(t/(hard?.0026:.0055))*e*(s(ph)+.19*s(ph*1.0017)+
          b*e*(.51*s(ph*2.002)+.31*s(ph*3.006)+.15*e*s(ph*5.013))+
          Math.exp(-66*t)*(.17*s(653*t)+.38*breath()));
      }];
    }
    case 'reed': case 'pipe': {
      const reed=voice==='reed';
      return [.155,t=>{
        const wobble=s(flutter*t+phi), amount=ease(t/.33);
        const x=f*t+f*.00015*amount*wobble-.034*(1-Math.exp(-t*25));
        const air=breath()*(.039+.13*Math.exp(-31*t));
        const core=reed?.28*s(x*2)+.17*s(x*3)+.061*s(x*5):.11*s(x*2)+.087*s(x*3);
        return ease(t/Math.min(d*.48,reed?.052:.081))*(.81+.19*Math.exp(-4*t)+.029*wobble)*
          (s(x)+core+air+.19*s(x*1.0026));
      }];
    }
    case 'hush': case 'bow': case 'iron': {
      const bow=voice==='bow', metal=voice==='iron';
      return [metal?1.15:bow?.41:.62,t=>{
        const x=f*t+f*.000091*s(4.4*t+phi), y=x*a+.04*s(.66*t+phi);
        const swell=ease(t/Math.min(.46,d*.44))*(.74+.17*s(.19*t+phi)+.09*s(.61*t));
        if(metal) return swell*(.72*s(y+.25*s(1.414*x))+.28*s(x*2.017)+.105*s(x*2.715));
        const edge=bow?.34*s(2*x)+.24*s(3*y)+.15*s(4*y)+.09*s(5*x)+.08*breath():
          .12*s(2*x)+.08*s(3*y)+.028*breath();
        return swell*(.64*s(x)+.37*s(y*1.0035)+.27*s(x*.997)+edge);
      }];
    }
    case 'pizz': case 'bass': {
      const short=voice==='pizz';
      return [.125,t=>{
        const x=t*f+.042*(1-Math.exp(-36*t)), e=Math.exp(-(short?4.65:1.28)*t);
        return ease(t/(short?.006:.017))*e*(s(x)+.39*s(2*x)+e*(.2*s(3*x)+.15*s(4.007*x))+
          (short?.21:.05)*Math.exp(-33*t)*breath());
      }];
    }
    case 'frame': case 'deep': {
      const deep=voice==='deep', b=deep?3.95:8.35;
      return [.125,t=>{
        const ph=f*t+.68*(1-Math.exp(-54*t)), e=Math.exp(-b*t);
        return ease(t/.0027)*e*(s(ph)+.49*e*s(1.533*ph)+.23*e*s(2.148*ph)+
          .52*Math.exp(-37*t)*breath());
      }];
    }
    case 'grain': case 'rim': {
      const rim=voice==='rim';
      return [.038,t=>ease(t/.002)*Math.exp(-(rim?27:32)*t)*(breath()*1.7+
        (rim?.55*s(t*f)+.28*s(t*f*1.733):.06*s(t*f*3)))];
    }
    default: throw new Error(voice);
  }
}
const notes=x=>x.split(' ').map(key);
const tone=n=>440*2**((n-69)/12);
// The entire dry mix lives on a ring. Even notes played a fraction early and releases
// crossing bar 32/40/24 are present on the other side of sample 0.
class Reel {
  constructor(id,title,bpm,bars,seed){
    this.id=id; this.title=title; this.bpm=bpm; this.bars=bars; this.r=rng(seed);
    this.beat=60/bpm; this.N=Math.round(bars*4*this.beat*rate);
    this.L=new Float64Array(this.N); this.R=new Float64Array(this.N);
    this.send=new Float64Array(this.N); this.count={};
  }
  add(voice,beat,n,beats,gain,pan=0,room=.24){
    const f=tone(key(n)), rnd=this.r, N=this.N, dt=1/rate;
    const drift=.008*rnd();
    const dur=beats*this.beat, start=Math.round((beat*this.beat+(beat===0?.005+drift*.44:drift))*rate);
    const noteGain=gain*(1+.055*rnd()), p=clamp(pan+.035*rnd(),-.94,.94);
    const left=noteGain*Math.sqrt(.5-.5*p), right=noteGain*Math.sqrt(.5+.5*p);
    const {L,R,send}=this;
    this.count[voice]=(this.count[voice]??0)+1;
    const [tail,osc]=synth(voice,f,dur,rnd);
    const length=Math.ceil((dur+tail)*rate);
    for(let j=0,k=(start+N)%N;j<length;j++,k++){
      if(k===N) k=0;
      const t=j*dt, v=osc(t)*ease((dur+tail-t)/tail);
      L[k]+=v*left; R[k]+=v*right; send[k]+=v*noteGain*room;
    }
  }
  // Tuple strings are pitch:onset:length[:accent]; offsets and lengths in quarter beats.
  line(voice,bar,score,gain,pan,room=.3,transpose=0){
    for(const token of score.trim().split(/\s+/)){
      const [n,b,d,v='1']=token.split(':');
      this.add(voice,4*bar+Number(b),key(n)+transpose,Number(d),gain*Number(v),pan,room);
    }
  }
  bed(voice,beat,chord,d,gain,width,room){
    chord.forEach((n,i)=>this.add(voice,beat+i*.029,n,d,gain,(i%2?-1:1)*width*(1-.11*i),room));
  }
}

// 铃庭晚风 / 4 x 8 bars. Each line of melody spans two bars.
function town(){
  const t=new Reel('town','铃庭晚风',80,32,31673);
  const chords={
    D:'D2 A3 D4 E4 F#4', A:'C#3 A3 B3 E4 A4', B:'B2 F#3 A3 D4 F#4',
    G:'G2 B3 D4 F#4 A4', F:'F#2 A3 D4 E4 A4', E:'E2 G3 B3 D4 F#4',
    S:'A2 G3 B3 D4 E4', Q:'A2 G3 B3 C#4 E4', H:'D3 G3 B3 D4 E4',
    M:'F#2 A3 C#4 E4 A4', C:'C3 G3 B3 D4 E4', W:'B2 F#3 A3 C#4 D4'
  };
  const score=[
    'A4:.53:.39 D5:1:.87 B4:2.03:.44 A4:2.57:.72 F#4:4:1.45 E4:5.57:.66',
    'F#4:0:.92 A4:1.56:.32 B4:2:1.23 D5:3.55:.4 E5:4:1.64 D5:6:.48 B4:6.55:.52',
    'A4:0:1.28 F#4:1.55:.33 E4:2:.89 A4:3.55:.36 G4:4:1.12 B4:5.57:.36 D5:6:.78',
    'B4:0:1.45 A4:1.56:.33 E4:2:.95 C#4:4.5:.42 E4:5:1.71',
    'A4:0:.41 D5:.55:1.19 E5:2:.37 D5:2.55:.78 A4:4:1.37 B4:5.55:.36 A4:6:.92',
    'F#4:.5:.34 A4:1:.78 C#5:2:.46 D5:2.57:1.08 B4:4:1.43 F#4:5.58:.31 G4:6:1.06',
    'A4:0:1.35 E5:1.55:.36 F#5:2:.93 E5:3.54:.35 D5:4:1.74 A4:6:.63',
    'G4:.53:.33 B4:1:.86 D5:2.55:.38 C#5:3:.67 B4:4:1.27 A4:5.58:1.16',
    'E4:.5:.37 G4:1:.84 B4:2:1.17 D5:3.52:.37 C#5:4:1.53 A4:6:.37 E4:6.55:.53',
    'G4:0:.75 B4:1:.38 E5:2:1.62 D5:4:.78 B4:5:.43 G4:5.56:.71',
    'A4:0:1.38 C#5:1.57:.38 E5:2:.82 C#5:3:.43 B4:4:1.55 A4:6:.41 F#4:6.55:.72',
    'G4:0:1.73 D4:2:.47 E4:2.58:.85 G4:4:.87 A4:5.57:1.17',
    'A4:.52:.4 D5:1:1.24 B4:2.58:.4 A4:3:.71 F#4:4:.9 E4:5:.33 F#4:5.54:1.36',
    'B4:0:.77 A4:1:.48 F#4:1.55:.38 D4:2:1.42 G4:4.54:.32 B4:5:.86 D5:6:1.36',
    'E5:0:1.29 D5:1.58:.35 A4:2:.76 F#4:3.56:.31 G4:4:1.72 B4:6:.74',
    'D5:0:.9 B4:1.56:.39 A4:2:1.42 E4:4:1.78 A3:6:.73'
  ];
  score.forEach((line,i)=>{
    const lead=i<4||i===14?'wood':i<8||i===15?'pipe':i<12?'reed':'wood';
    t.line(lead,2*i,line,lead==='wood'?.344:.226,.04,.38);
  });
  const patterns=[[[.02,1],[.58,2],[1.57,3],[2.5,2],[3.05,1]],[[0,2],[1.05,1],[2.06,3],[2.61,4]],
    [[0,1],[.55,3],[1,2],[2.54,1],[3.57,3]],[[0,2],[1.58,1],[2.08,4]]];
  [...'DABGFESQDABGFDEQEMCHMWESDABGFESQ'].forEach((symbol,b)=>{
    const c=notes(chords[symbol]), beat=4*b, mid=b>=16&&b<24;
    t.add('bass',beat,c[0],2.78,.289,0,.12);
    if(b%4!==3) t.add('bass',beat+(b%2?2.58:2.08),c[0]+(b%2?12:7),.86,.127,0,.12);
    t.bed('hush',beat+.06,[c[1],c[2],c[3]],3.28,mid?.122:.089,.65,.48);
    for(const [off,j] of patterns[(b+(mid?1:0))%4]){
      if(b===31&&off>1.8)continue;
      t.add('wood',beat+off,c[j]-(j===4&&c[j]>=69?12:0),.86,.119,j%2?-.35:.36,.33);
    }
    if([1,5,9,13,21,27,29].includes(b)) t.line('citrine',b,`${c[2]+12}:3.07:.51 ${c[3]+12}:3.63:.63`,.073,.57,.54);
    if(b===23||b===7) t.add('wood',beat+3.5,64,.57,.154,-.33,.49);
  });
  return t;
}

// Decaying combs and allpasses, run through the last four seconds before rendering
// frame zero. All delay lines are well below quantization error at this horizon.
function space(t){
  const {L,R,N,send}=t, d=t.id==='field'?1.08:t.id==='town'?1.83:2.14;
  const wet=new Float64Array(N);
  for(const [side,out] of [L,R].entries()){
    wet.fill(0);
    for(const delay of (side?[1451,1559,1787,2063,2377,2633]:[1373,1511,1709,1889,2297,2539])){
      const ring=new Float64Array(delay), feedback=10**(-3*delay/(rate*d));
      let lo=0,j=0;
      for(let k=-4*rate;k<N;k++){
        const y=ring[j]; lo+=.49*(y-lo);
        ring[j]=send[k<0?k+N:k]+feedback*lo;
        if(k>=0) wet[k]+=y*.151;
        if(++j===delay) j=0;
      }
    }
    for(const n of [883,491,331,163]){
      const delay=n+side*18, ring=new Float64Array(delay);
      for(let k=-rate,j=0;k<N;k++){
        const x=wet[k<0?k+N:k], y=ring[j]-.59*x;
        ring[j]=x+.59*y;
        if(k>=0) wet[k]=y;
        if(++j===delay) j=0;
      }
    }
    for(let k=0;k<N;k++) out[k]+=wet[k];
  }
}

function biquad(src,b0,b1,b2,a1,a2){
  const data=new Float64Array(src.length);
  let x1=0,x2=0,y1=0,y2=0;
  for(let k=-rate;k<src.length;k++){
    const x=src[k<0?k+src.length:k], y=b0*x+b1*x1+b2*x2-a1*y1-a2*y2;
    x2=x1; x1=x; y2=y1; y1=y;
    if(k>=0) data[k]=y;
  }
  return data;
}
function clearSub(src){
  const w=tau*28/rate, co=Math.cos(w), a=1+Math.sin(w)/Math.SQRT2, b=(1+co)/(2*a);
  return biquad(src,b,-2*b,b,-2*co/a,(2-a)/a);
}
const db=x=>20*Math.log10(Math.max(x,1e-12));
const round=x=>Number(x.toFixed(4));
const sha=data=>createHash('sha256').update(data).digest('hex');
// Compare stereo loudness with K-weighting and gated 400-ms power (offline estimate).
function loudness(L,R){
  const step=rate/10, blocks=new Float64Array(L.length/step);
  for(const src of [L,R]){
    const top=biquad(src,1.53512485958697,-2.69169618940638,1.19839281085285,-1.69065929318241,.73248077421585);
    const w=biquad(top,1,-2,1,-1.99004745483398,.99007225036621);
    for(let i=0;i<blocks.length;i++){
      let sum=0;
      for(let k=i*step;k<(i+1)*step;k++) sum+=w[k]*w[k];
      blocks[i]+=sum/step;
    }
  }
  const gate=10**((-70+.691)/10), passed=[];
  for(let j=3;j<blocks.length;j++){
    const power=(blocks[j]+blocks[j-1]+blocks[j-2]+blocks[j-3])/4;
    if(power>gate) passed.push(power);
  }
  const avg=a=>a.reduce((x,y)=>x+y,0)/a.length;
  const lower=avg(passed)*.1;
  return -.691+10*Math.log10(avg(passed.filter(p=>p>lower)));
}
function write(t){
  const {N,id}=t;
  space(t);
  const L=clearSub(t.L), R=clearSub(t.R);
  const target={town:-19.5,field:-18.2,boss:-18.2}[id];
  const level=10**((target-loudness(L,R))/20);
  const data=Buffer.alloc(44+N*4), dither=rng(12318);
  data.write('RIFF'); data.writeUInt32LE(data.length-8,4); data.write('WAVEfmt ',8);
  data.writeUInt32LE(16,16); data.writeUInt16LE(1,20); data.writeUInt16LE(2,22);
  data.writeUInt32LE(rate,24); data.writeUInt32LE(rate*4,28); data.writeUInt16LE(4,32);
  data.writeUInt16LE(16,34); data.write('data',36); data.writeUInt32LE(4*N,40);
  function pcm(x){
    // Gentle stereo-independent saturation only above -7 dBFS, no hard clipping.
    const a=Math.abs(x), y=a<.445?x:Math.sign(x)*(.445+.324*Math.tanh((a-.445)/.324));
    return Math.round(y*32768+.5*(dither()+dither()));
  }
  for(let i=0;i<N;i++){
    data.writeInt16LE(pcm(L[i]*level),44+4*i);
    data.writeInt16LE(pcm(R[i]*level),46+4*i);
  }
  fs.writeFileSync(join(root,id+'.wav'),data);
}

// 出山 / E Dorian, with borrowed C and Bm. A — B — A' — timber break — B'.
function field(){
  const t=new Reel('field','出山',120,40,610243);
  const chords={E:'E2 B2 G3 B3 D4 E4',A:'A2 E3 A3 C#4 E4 G4',D:'D2 A2 F#3 A3 D4 E4',
    G:'G2 D3 G3 B3 D4 F#4',B:'B1 F#2 A3 B3 D4 F#4',C:'C2 G2 G3 B3 C4 E4',F:'F#2 C#3 A3 C#4 E4 F#4'};
  const lines=[
    'B3:0:.4 E4:.76:.46 G4:1.5:.8 F#4:2.75:.34 E4:3.25:.54 A4:4:.8 E4:5.5:.41 C#4:6:.87',
    'D4:0:.78 F#4:1:.4 A4:1.75:.84 E4:3:.41 D4:3.52:.38 B3:4:1.14 G3:5.5:.42 B3:6.25:.66',
    'B3:.5:.4 E4:1:.44 G4:1.75:.56 B4:2.5:.82 A4:3.5:.39 G4:4:1.16 E4:5.5:.6 B3:6.75:.52',
    'F#4:0:.62 D4:.75:.44 B3:1.51:.62 A3:2.25:.7 B3:3.48:.37 D4:4:.86 F#4:5.5:1.36',
    'G4:0:1.25 D5:1.51:.35 B4:2:.65 A4:3:.36 G4:3.56:.32 A4:4:1.54 F#4:6:.41 E4:6.75:.75',
    'C#4:0:.62 E4:.75:.46 A4:1.5:1.12 B4:3:.33 C#5:3.5:.42 B4:4:1.18 G4:5.75:.46 E4:6.5:.75',
    'G4:.5:.45 B4:1:.77 E5:2:1.2 D5:3.5:.29 C#5:4:.97 A4:5.5:.43 E4:6:1.3',
    'F#4:0:.67 A4:.75:.47 D5:1.51:1.3 A4:3.27:.36 B4:4:.91 F#4:5.5:.43 D4:6.26:.77',
    'B3:0:.43 E4:.75:.47 G4:1.5:.72 F#4:2.5:.35 E4:3:.67 C#4:4:.7 E4:4.76:.46 A4:5.5:.63 B4:6.5:.81',
    'D5:0:1.16 A4:1.5:.42 F#4:2:.68 E4:3.27:.35 B3:4:1.12 E4:5.51:1.29',
    'B4:.5:.35 G4:1:.44 E4:1.75:.45 G4:2.5:.82 B4:3.5:.38 E5:4:1.22 D5:5.76:.59 B4:6.51:.85',
    'A4:0:.68 E4:.76:.4 C#4:1.51:.64 E4:2.26:.4 A4:3:1.04 F#4:4.5:.45 D4:5:.63 B3:6:1.19',
    'E4:.53:.34 B3:1:.67 G3:2.52:.67 D4:4.76:.48 A3:5.51:.81 F#3:6.5:.97',
    'G3:0:1.39 B3:2.5:.49 E4:3.25:.58 F#4:4:1.13 D4:5.75:.59',
    'G4:0:.63 E4:1.51:.46 B3:2:.75 G3:3.25:.49 A3:4:.72 C#4:5.51:.49 E4:6.26:.69',
    'A4:0:1.17 E4:1.5:.49 C#4:2.5:.54 B3:4:1.88'
  ];
  lines.push(lines[4],lines[5],
    'G4:.5:.43 B4:1:.82 E5:2:.84 B4:3:.41 G4:3.5:.33 A4:4:.89 C#5:5:.48 A4:5.75:.5 E4:6.5:.79',
    'F#4:0:.68 A4:.75:.39 D5:1.51:1.08 A4:3.24:.32 B4:4:.83 D4:5.5:.41 F#4:6.25:.53 B3:7.5:.31');
  lines.forEach((line,i)=>{
    const lead=i<4?'reed':i<8?'pipe':i<12?'wood':i<16?'citrine':'reed';
    t.line(lead,2*i,line,lead==='wood'||lead==='citrine'?.37:.244,.038,.25);
  });
  const harmony='EADGECBBGDAECADBEADEECABEDCBEAFBGDAECADB';
  assert.equal(harmony.length,t.bars);
  [...harmony].forEach((sym,b)=>{
    const c=notes(chords[sym]), q=4*b, cut=b>=24&&b<28, lift=b%8>5, open=b>=8&&b<16||b>=32;
    const pattern=cut?[[0,0,1.1],[2.5,1,.65]]:b%2?
      [[0,0,1],[.75,1,.54],[1.5,0,.73],[2.5,2,.59],[3.25,1,.57]]:
      [[0,0,1],[.5,0,.39],[1.52,1,.75],[2,0,.86],[3,1,.49],[3.52,2,.58]];
    for(const [o,j,v] of pattern) t.add('pizz',q+o,c[j],cut?.96:.46,.357*v,0,.12);
    const upbeats=lift?[.51,1.26,2.51]:b%3?[.5,1.76,2.5,3.52]:[.5,1.5,2.28,3];
    if(!cut) upbeats.forEach((o,j)=>{
      t.add('citrine',q+o,c[2+(j+b)%4],.31,.133,j%2?.49:-.4,.195);
      if(j===1||j===3) t.add('wood',q+o+.024,c[2+(j+b+2)%4],.36,.109,-.37,.22);
    });
    if(open||b%4===3||cut) t.bed('hush',q,[c[2],c[3],c[4]],3.1,cut?.109:.078,.53,.36);
    if(open) t.add('bass',q,c[0],2.56,.135,0,.124);
    if(b%4===3) t.line('wood',b,`${c[3]+12}:2.74:.39 ${c[4]+12}:3.27:.42`,.116,-.43,.36);
    if(cut&&b%2) return;
    const drum=cut?[0]:b%4===3?[0,1.5,2.75]:b%2?[0,1.5,2.5,3.25]:[0,.75,2,3.5];
    drum.forEach((o,i)=>t.add('frame',q+o,i===0?38:i%2?45:40,.54,[.367,.158,.278,.125][i],-.08,.175));
    if(!cut){
      for (const o of b%4===3?[1,2.5,3,3.25]:[1,3]) t.add('rim',q+o,62,.25,o===1||o===3?.222:.114,.19,.12);
      for (const o of b%2?[.53,1.55,2.52,2.78]:[.53,1.53,2.56,3.52]) t.add('grain',q+o,71,.16,.085,.36,.07);
    }
  });
  return t;
}

// 闸内回声 / rotating groups of 3+3+2 eighths, D with a lowered second.
function boss(){
  const t=new Reel('boss','闸内回声',80,24,73191);
  const chords={D:'D2 A2 D3 F3 A3', P:'D2 A2 D3 Eb3 G3', B:'Bb1 F2 D3 F3 Bb3',
    G:'G1 D2 G2 Bb2 D3', E:'Eb2 Bb2 Eb3 G3 Bb3', C:'C2 G2 C3 Eb3 G3',
    A:'A1 E2 A2 D3 E3', F:'F2 C3 F3 A3 C4'};
  const lines=[
    'D3:0:1.17 A3:1.5:.56 Eb4:2.25:.6 D4:3:1.84 A3:5.5:.45 G3:6.25:1.26',
    'F3:0:1.31 Bb3:1.53:1.12 A3:3:.48 G3:3.75:1.41 D3:6:.84',
    'D3:.5:.63 A3:1.5:.52 Eb4:2.25:.61 D4:3:1.25 G4:4.5:1.06 Eb4:6:1.3',
    'C4:0:1.21 G3:1.53:.76 Eb3:2.53:.55 D3:3.52:1.94 A2:6:.76',
    'D4:0:1.23 Bb3:1.52:.64 G3:2.25:1.17 A3:3.53:.49 Bb3:4:1.37 Eb4:5.51:1.27 G4:7:.64',
    'F4:0:1.43 C4:1.56:.63 A3:2.25:.71 D4:3.1:1.53 A3:5.54:.64 F3:6.27:1.22',
    'G3:0:1.09 Bb3:1.52:.58 D4:2.26:1.35 Eb4:4:1.25 G4:5.5:.63 Eb4:6.26:.81',
    'C4:0:1.27 G3:1.51:.57 Eb3:2.25:.66 D3:3.01:1.36',
    'D3:0:.73 A3:.76:.53 D4:1.5:.52 Eb4:2.25:.63 D4:3:1.16 A3:4.48:.76 G3:5.52:.62 Eb3:6.27:.92',
    'Bb3:0:1.08 F3:1.5:.78 D3:2.49:.51 G3:3:1.64 D4:5.5:.52 Bb3:6.25:.94',
    'F4:0:1.29 D4:1.5:.55 A3:2.25:.63 D4:3:1.94 Eb4:5.5:1.26 Bb3:7:.54',
    'G3:0:1.36 Eb3:1.51:.54 C3:2.26:.63 D3:3:1.48 A2:5.51:1.24'
  ];
  lines.forEach((line,i)=>{
    t.line(i%4===2?'pipe':'reed',i*2,line,i<4?.191:.211,-.035,.395);
    if(i===0||i===8||i===10)t.line('wood',i*2,line,.166,-.28,.28);
  });
  const harmony='DPBGDECDGEFDBECADPBGDECA';
  assert.equal(harmony.length,t.bars);
  [...harmony].forEach((sym,b)=>{
    const c=notes(chords[sym]), q=b*4, air=b===7||b===15||b===23, push=b>=16;
    t.add('bow',q-.09,c[0],air?1.37:3.72,.303,-.04,.202);
    t.add('bass',q,c[0],air?1.15:2.75,.207,.03,.098);
    if(!air) t.bed('bow',q+.22,[c[1],c[2]],3.22,.132,.51,.32);
    if(b%4===1||b%4===2){
      t.add('iron',q+.28,c[4]+12,1.88,.062,.75,.79);
      t.add('iron',q+1.33,c[3]+12,1.53,.055,-.72,.74);
    }
    if(air){ t.add('deep',q,33,.73,.247,0,.41);return; }
    const hits=b%4===0?[0,1.5,3]:b%4===1?[.75,2.5]:b%4===2?[0,1.5,2.25]:[0,2,3.5];
    hits.forEach((o,i)=>{
      t.add('deep',q+o,[33,40,36][i],1.04,[.448,.226,.314][i],i%2?-.175:.119,.34);
      t.add('pizz',q+o,c[i],.52,.191,.28,.23);
    });
    const chops=push?[0,.75,1.5,2.25,3]:b%2?[.77,2.28]:[.52,1.53,3.24];
    chops.forEach((o,i)=>{
      if(push) t.add('frame',q+o,46,.37,i%2?.132:.192,-.25,.16);
      t.add('citrine',q+o,c[1+i%3],.43,i%2?.172:.134,i%2?-.37:.42,.24);
    });
  });
  return t;
}

const catalog=[['town','铃庭晚风',96,town],['field','出山',80,field],['boss','闸内回声',72,boss]];
if(!process.argv.includes('--check')){
  for(const [id,title,seconds,make] of catalog){
    const reel=make();
    assert.equal(reel.bars*240/reel.bpm,seconds);
    write(reel);
    console.log(id,title,reel.N,reel.count);
  }
}

function verify([id,title,seconds]){
  const data=fs.readFileSync(join(root,id+'.wav')), N=rate*seconds;
  assert.equal(data.toString('ascii',0,4),'RIFF');
  assert.equal(data.toString('ascii',8,16),'WAVEfmt ');
  assert.equal(data.toString('ascii',36,40),'data');
  assert.equal(data.readUInt32LE(4),data.length-8);
  assert.equal(data.readUInt32LE(40),N*4);
  assert.equal(data.length,44+N*4);
  assert.deepEqual([20,22,32,34].map(k=>data.readUInt16LE(k)),[1,2,4,16]);
  assert.equal(data.readUInt32LE(24),rate);
  const L=new Float64Array(N), R=new Float64Array(N);
  for(let k=0;k<N;k++){
    L[k]=data.readInt16LE(44+k*4)/32768;
    R[k]=data.readInt16LE(46+k*4)/32768;
  }
  let cross=0,peak=0;
  for(let k=0;k<N;k++){
    peak=Math.max(peak,Math.abs(L[k]),Math.abs(R[k])); cross+=L[k]*R[k];
  }
  const powers=[];
  const channels=[L,R].map(x=>{
    let sum=0,power=0;
    const diff=new Uint32Array(65536);
    for(let k=0;k<N;k++){
      sum+=x[k]; power+=x[k]*x[k];
      if(k) diff[32768*Math.abs(x[k]-x[k-1])]++;
    }
    powers.push(power);
    let p99=0,total=0;
    while(total<(N-1)*.99) total+=diff[p99++];
    --p99;
    const seamStep=32768*Math.abs(x[0]-x[N-1]);
    const edgeDb=[0,N-960].map(k=>{
      let ss=0;
      for(let j=k;j<k+960;j++) ss+=x[j]*x[j];
      return round(db(Math.sqrt(ss/960)));
    });
    assert.ok(seamStep<=p99&&Math.min(...edgeDb)>-55&&Math.abs(sum/N)<.0001);
    return {rmsDbFS:round(db(Math.sqrt(power/N))),mean:sum/N,seamStepLSB:seamStep,trackStepP99LSB:p99,firstLast20msDbFS:edgeDb};
  });
  const integrated=loudness(L,R), corr=cross/Math.sqrt(powers[0]*powers[1]);
  assert.ok(corr>.2&&corr<.99999&&db(peak)<-2&&integrated>-21&&integrated<-17);
  assert.ok(L[0]!==L[N-1]||R[0]!==R[N-1]);
  return {id,title,seconds,loopFrames:[0,N],bytes:data.length,sha256:sha(data),
    peakDbFS:round(db(peak)),approxLUFS:round(integrated),stereoCorrelation:round(corr),channels};
}
const results={version:'v01',dateShanghai:'2026-12-25',node:process.version,format:'WAVE PCM16 stereo',rate,
  rendererSHA256:sha(fs.readFileSync(fileURLToPath(import.meta.url))),tracks:catalog.map(verify)};
console.log(JSON.stringify(results,null,2));
const report=join(root,'verification.json');
if(process.argv.includes('--check')&&fs.existsSync(report)){
  const previous=JSON.parse(fs.readFileSync(report));
  assert.deepEqual(previous.tracks.map(x=>x.sha256),results.tracks.map(x=>x.sha256));
}else fs.writeFileSync(report,JSON.stringify(results,null,2)+'\n');
