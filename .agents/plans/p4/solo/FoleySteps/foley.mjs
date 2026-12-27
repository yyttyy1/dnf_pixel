// Mono, causal synthesis. All times are in milliseconds. No recorded sources.
export const SR = 44100;
const tau = Math.PI * 2;
export const samples = ms => Math.round(ms * SR / 1000);
export const peak = x => x.reduce((p,y) => Math.max(p,Math.abs(y)), 0);
export const db = d => 10 ** (d / 20);

export function random(seed) {
  let state = seed >>> 0;
  return (a = 0, b = 1) => {
    state ^= state << 13; state ^= state >>> 17; state ^= state << 5;
    return a + (b-a) * (state >>> 0) / 4294967296;
  };
}

// Exponential release. Rise and release are independent time constants.
function envelope(rise, tail) {
  const up = Math.exp(-1000/(SR*rise)), down = Math.exp(-1000/(SR*tail));
  const norm = (1 + rise/tail) ** (1 + rise/tail) * (tail/rise) ** (rise/tail);
  let a = 1, b = norm;
  return () => { const v = (1-a)*b; a *= up; b *= down; return v; };
}

export class Contact {
  constructor(seed, length) {
    this.r = random(seed);
    this.pcm = new Float64Array(samples(length));
  }

  // Band-limited, short noise packets. Scale by filter energy so center and Q
  // can change without turning a tiny piece of gravel into the loudest event.
  grain(ms, hz, q, gain, rise, tail) {
    const w = tau*hz/SR, alpha = Math.sin(w)/(2*q), k = alpha/(1+alpha);
    const c = 2*Math.cos(w)/(1+alpha), d = 2*k-1;
    const env = envelope(rise,tail), {pcm,r} = this;
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    const stop = Math.min(pcm.length,samples(ms+tail*9));
    gain *= Math.sqrt(3*k);
    for(let i=samples(ms); i<stop; ++i) {
      const x = r(-1,1), y = x - x2 + c*y1 + d*y2;
      pcm[i] += y*gain*env();
      x2=x1; x1=x; y2=y1; y1=y;
    }
  }

  // Damped elastic modes: each flexing part or wood board has several
  // inharmonic resonances, struck at slightly different instants.
  modes(ms, scale, gain, rise, decay, partials, detune=.035) {
    const {r,pcm} = this;
    for(const [freq,amp,tail] of partials) {
      const hz = freq*scale*r(1-detune,1+detune), dur = tail*decay*r(.83,1.14);
      const start = ms+r(0,Math.min(.8,rise));
      const stop = Math.min(pcm.length,samples(start+dur*9));
      const env = envelope(rise,dur), p = r(-.4,.4);
      const c = 2*Math.cos(tau*hz/SR), g = amp*gain*r(.8,1.1);
      let a = Math.sin(p), b = Math.sin(p+tau*hz/SR);
      for(let i=samples(start); i<stop; ++i) {
        pcm[i] += a*g*env();
        const y = c*b-a; a = b; b = y;
      }
    }
  }

  // Nearby diffuse reflections, not a metrical delay. Keep the direct
  // component centered, and dull the reflected high end.
  finish(room) {
    const {r,pcm} = this, wet = new Float64Array(pcm.length);
    for(let tap=0; tap<22; ++tap) {
      const ms = 6+tap*2.9+r(-1.1,1.1), offset = samples(ms);
      const g = (tap%2 ? 1 : -1)*room*r(.045,.13)*Math.exp(-ms/36);
      const f = 1-Math.exp(-tau*r(2100,5200)/SR);
      let z = 0;
      for(let i=offset; i<pcm.length; ++i) {
        z += f*(pcm[i-offset]-z);
        wet[i] += z*g;
      }
    }
    // Two DC blockers, roll off the top octave, and taper to digital silence.
    const hp=1-Math.exp(-tau*42/SR), lp=1-Math.exp(-tau*9300/SR);
    let h1=0, h2=0, lo=0;
    const end=pcm.length-1, fade=samples(30);
    for(let i=0; i<pcm.length; ++i) {
      const x=pcm[i]+wet[i]; h1 += hp*(x-h1); h2 += hp*(x-h1-h2);
      lo += lp*(x-h1-h2-lo);
      pcm[i]=i<4 || i>end-4 ? 0 : lo*Math.min(1,(i-4)/12)*(i <= end-fade ? 1 : .5-.5*Math.cos(Math.PI*(end-i)/fade));
    }
    return pcm;
  }
}
