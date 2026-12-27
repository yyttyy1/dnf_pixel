// Time and envelope parameters in ms. All signal sources are generated here.
export const rate = 44100;
const tau = 2 * Math.PI, frames = ms => Math.round(ms * rate / 1000);
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));
const smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x));
const pair = n => [new Float64Array(n), new Float64Array(n)];

export function scene(id, ms) {
  const n = frames(ms), [left,right] = pair(n);
  let rng = 16186357;
  for (const c of id) rng = Math.imul(rng ^ c.charCodeAt(0), 16777619);
  function rand() {
    rng ^= rng << 13; rng ^= rng >>> 17; rng ^= rng << 5;
    return (rng >>> 0) / 4294967296;
  }
  // Exponential decay after the crest; optional tail sustain. Pan follows the source.
  function layer(at, len, gain, pan, attack, decay, fn, hold=0) {
    const i0 = frames(at), size = frames(len), [p0,p1] = Array.isArray(pan) ? pan : [pan,pan];
    if(i0 < 0 || i0 >= n) throw Error(`Layer out of range: ${id} @ ${at}`);
    const release = Math.min(.26*len, 45);
    for(let j = 0; j < Math.min(size,n-i0); j++) {
      const t = j*1000/rate, u = t/len, p = clamp(p0 + (p1-p0)*smooth(u), -.96, .96);
      const env = smooth(t/attack) * Math.exp(-Math.max(0,t-attack-hold)/decay) * smooth((len-t)/release);
      const val = fn(t,u)*env*gain;
      left[i0+j] += val*Math.sqrt(1-p); right[i0+j] += val*Math.sqrt(1+p);
    }
  }
  // Exponential pitch bend, optional independent vibrato, FM or oscillator bank.
  function tone(at,len,vol,pan,from,to,bend,decay,o={}) {
    let phase = o.phase ?? 0;
    const {vib=0, period=76, rough=0, ratio=2.31, partials=[1], attack=1, hold=0, step=0} = o;
    layer(at,len,vol,pan,attack,decay,(t) => {
      const x = step ? step*Math.floor(t/step) : t;
      const hz = (to+(from-to)*Math.exp(-x/bend))*(1+vib*Math.sin(tau*t/period));
      phase += hz*tau/rate;
      const p = phase + rough*Math.sin(phase*ratio)*Math.exp(-t/(.6*decay));
      let value = 0;
      for(let k=0;k<partials.length;k++) value += partials[k]*Math.sin(p*(k+1));
      return value;
    },hold);
  }
  // Swept constant-peak biquad. Normalize the energy when bandwidth changes.
  function air(at,len,vol,pan,from,to,q,attack,decay,flutter=0) {
    let x1=0,x2=0,y1=0,y2=0;
    const speed = .08 + rand()*.16;
    layer(at,len,vol,pan,attack,decay,(t,u) => {
      const freq = clamp(from*Math.pow(to/from,u),55,15000);
      const w = tau * freq / rate, alpha=Math.sin(w)/(2*q), x = 2*rand()-1;
      const y = (alpha*(x-x2)+2*Math.cos(w)*y1-(1-alpha)*y2)/(1+alpha);
      x2=x1; x1=x; y2=y1; y1=y;
      return y*Math.sqrt((1+alpha)/alpha) * (1+flutter*Math.sin(t*speed)*Math.cos(.057*t));
    });
  }
  return {tone,air,rand,encode: () => master(id,left,right,rand)};
}

// Four independent delays, orthogonal feedback and HF absorption on every reflection.
function room(l,r,style,long) {
  const [base,g,damp,send] = {
    a: [12,.42,.61,.10], b: [24,.61,.43,.23], c: [31,.57,.31,.20]
  }[style];
  const d = [1,1.213,1.569,1.789].map(k=>new Float64Array(frames(base*k*(long?1.19:1))));
  const f=g+(long ? .085 : 0), wet=send*(long?1.15:1);
  let a=0,b=0,c=0,h=0;
  for(let i=0;i<l.length;i++) {
    const x=i%d[0].length,y=i%d[1].length,z=i%d[2].length,w=i%d[3].length;
    a+=damp*(d[0][x]-a); b+=damp*(d[1][y]-b); c+=damp*(d[2][z]-c); h+=damp*(d[3][w]-h);
    d[0][x]=l[i]+f*(a+b+c+h)*.5; d[1][y]=r[i]+f*(a-b+c-h)*.5;
    d[2][z]=.65*r[i]+f*(a+b-c-h)*.5; d[3][w]=-.65*l[i]+f*(a-b-c+h)*.5;
    l[i]+=wet*(a+c-.45*h); r[i]+=wet*(b-h+.45*c);
  }
}

function master(id,l,r,rand) {
  const n=l.length;
  room(l,r,id[0],/clear|death/.test(id));
  let peak=0;
  for(const ch of [l,r]) {
    let dc=0,aa=0;
    for(let i=0;i<n;i++) {
      dc+=.003*(ch[i]-dc); aa+=.78*(ch[i]-dc-aa);
      ch[i]=aa*smooth(i/frames(.7))*smooth((n-1-i)/frames(38));
      peak=Math.max(peak,Math.abs(ch[i]));
    }
  }
  if(!Number.isFinite(peak) || peak<=1e-5) throw Error(`Invalid audio: ${id}`);
  // Correct for the crest factor of each family without flattening the five beats.
  const drive = ({
    'a/combo':1.67,'a/hit':1.71,'a/enemy':1.81,'a/death':.94,'a/hurt':1.24,
    'b/swing':1.96,'b/death':.75,
    'c/combo':1.12,'c/death':.82,'c/hurt':1.15,'c/clear':.88
  })[id] ?? (/clear/.test(id)?1.06: /combo|swing/.test(id)?1.37:1.54);
  const gain = 32767 * .705 / Math.tanh(drive);
  const wav = Buffer.alloc(44+n*4);
  wav.write('RIFF'); wav.writeUInt32LE(wav.length-8,4); wav.write('WAVEfmt ',8);
  wav.writeUInt32LE(16,16); wav.writeUInt16LE(1,20); wav.writeUInt16LE(2,22);
  wav.writeUInt32LE(rate,24); wav.writeUInt32LE(rate*4,28); wav.writeUInt16LE(4,32);
  wav.writeUInt16LE(16,34); wav.write('data',36); wav.writeUInt32LE(4*n,40);
  for(let i=1;i<n-1;i++) for(let j=0;j<2;j++) {
    const signal = Math.tanh((j?r[i]:l[i])*drive/peak);
    wav.writeInt16LE(Math.round(signal*gain + (rand()-rand())*smooth(Math.abs(signal)*400)),44+4*i+2*j);
  }
  return wav;
}
