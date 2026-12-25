// Deterministic, mono, sample-domain Foley. No sample files, sequencer or note data.
export const rate = 48000;
export const samples = ms => Math.round(ms * rate / 1000);
const TAU = 2 * Math.PI;
const ramp = v => .5 - .5 * Math.cos(Math.PI * Math.min(1, Math.max(0, v)));
export const db = v => 20 * Math.log10(Math.max(1e-9, v));
export const peak = a => a.reduce((v,x) => Math.max(v, Math.abs(x)), 0);
export const level = { A: .32, B: .24, C: .195, D: .142 };

export function synth(id, ms, priority, render) {
  let seed = 73591;
  for (const c of id) seed = Math.imul(seed ^ c.charCodeAt(0), 16777619);
  const noise = () => {
    seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
    return (seed >>> 0) / 2147483648 - 1;
  };
  const signal = new Float64Array(samples(ms));
  // Local attacks and releases keep offset transients click-free. Times in ms.
  function layer(start, len, gain, attack, decay, fn) {
    const at = samples(start), n = samples(len), rise = samples(attack), tail = samples(Math.min(20, len*.32));
    for(let i=0; i<n && at+i<signal.length; ++i) {
      const t=i/n, env=ramp(i/rise)*ramp((n-1-i)/tail)*Math.exp(-decay*t);
      signal[at+i] += fn(t,i/rate)*env*gain;
    }
  }
  function sweep(start,len,f0,f1,gain,attack=1.2,decay=4,bend=0,rough=0) {
    let phase=0;
    layer(start,len,gain,attack,decay,(u,t)=>{
      const f=f0+(f1-f0)*(bend ? -Math.expm1(-bend*u)/-Math.expm1(-bend) : u);
      phase+=TAU*f/rate;
      return Math.sin(phase+rough*Math.sin(phase*2.34))*(1+.035*Math.sin(t*TAU*38));
    });
  }
  // Constant-peak bandpass with a moving centre (blade air, gravel, cloth).
  function air(start,len,f0,f1,gain,q=1,attack=2,decay=3.8) {
    let x1=0,x2=0,y1=0,y2=0;
    layer(start,len,gain,attack,decay,u=>{
      const w=TAU/rate*f0*Math.pow(f1/f0,u), a=Math.sin(w)/(2*q);
      const x=noise(), y=(a*(x-x2)+2*Math.cos(w)*y1-(1-a)*y2)/(1+a);
      x2=x1; x1=x; y2=y1; y1=y;
      return y*Math.sqrt(q*rate/(f0*3));
    });
  }
  // Inharmonic modes of a struck object. Higher modes die out faster.
  function ring(start,len,f,gain,material='steel') {
    const modes={steel:[1,1.472,2.732,4.16,5.763],wood:[1,2.327,3.112,4.95],
      glass:[1,1.011,2.703,3.831,5.52], stone:[1,1.272,2.367,3.22,5.22]};
    modes[material].forEach((ratio,i)=>{
      const hz=ratio*f;
      if(hz>10800) return;
      sweep(start+i*.1,len,hz*(1+.007*i),hz,gain/(1+.72*i),.6+i*.31,3.5+i*1.6,6);
    });
  }
  function knock(start,f,gain=1,len=84,material='wood') {
    air(start,Math.min(18,len),3400,740,gain*.88,.8,.35,4);
    sweep(start,len,f*1.7,f*.86,gain*.7,.75,5,9,.24);
    ring(start+.5,len,f,gain*.62,material);
  }
  function debris(start,len,amount,gain,center=1850) {
    for(let i=0;i<amount;i++) {
      const p=(i+.45+.4*noise())/amount, hz=center*(1+noise()*.58);
      air(start+p*len,13+8*noise(),hz,hz*.71,gain*(1-p),2.5,.4,3);
    }
  }
  render({sweep,air,ring,knock,debris});
  let x1=0,y=0;
  for(let i=0;i<signal.length;i++) {
    y=.995*y+signal[i]-x1;
    x1=signal[i];
    signal[i]=y*ramp(i/samples(.4))*ramp((signal.length-1-i)/samples(12));
  }
  const max=peak(signal);
  if(!Number.isFinite(max)||max<1e-4) throw Error(`Bad synthesis: ${id}`);
  const drive = ({Hit:4.1,PlayerBlock:2.5,Perfect:2.34,WallStun:2.7})[id] ?? (priority==='A' ? 1.3 : 1.72);
  const trim = ({Swing:.72,UiError:.65})[id] ?? 1;
  return signal.map(x=>Math.tanh(drive*x/max)/Math.tanh(drive)*level[priority]*trim);
}

export function wave(signal) {
  const out=Buffer.alloc(44+2*signal.length);
  out.write('RIFF'); out.writeUInt32LE(out.length-8,4); out.write('WAVEfmt ',8);
  out.writeUInt32LE(16,16); out.writeUInt16LE(1,20); out.writeUInt16LE(1,22);
  out.writeUInt32LE(rate,24); out.writeUInt32LE(rate*2,28); out.writeUInt16LE(2,32);
  out.writeUInt16LE(16,34); out.write('data',36); out.writeUInt32LE(signal.length*2,40);
  for(let i=0;i<signal.length;i++) out.writeInt16LE(Math.round(32767*signal[i]),44+i*2);
  return out;
}
