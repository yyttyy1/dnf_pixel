// 竹影听潮 · deterministic stereo instrument rack. No samples or MIDI inputs.
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const out = fileURLToPath(new URL('../../../../tmp/p4-scoreb/', import.meta.url));
const rate = 44100, tau = Math.PI * 2, db = x => 20 * Math.log10(x);
const table = Float64Array.from({length:65536}, (_,i) => Math.sin(i*tau/65536));
const sin = cycles => table[(cycles*65536) & 65535];
const ease = x => x >= 1 ? 1 : x <= 0 ? 0 : x*x*(3-2*x);
const cut = hz => 1-Math.exp(-tau*hz/rate);

function note(name) {
  const m = /^([A-G])([#b]?)([1-7])$/.exec(name);
  if (!m) throw Error(`Bad note: ${name}`);
  return ({C:0,D:2,E:4,F:5,G:7,A:9,B:11})[m[1]] + ({'':0,'#':1,b:-1})[m[2]] + (+m[3]+1)*12;
}

// String soundboards. Each mode has its own pitch stretch and decay. A second,
// slightly drifting course gives the longer strings a beating tail.
const strings = {
  lute:[1,.48,.23,.28,.13,.025,.04,.075,.03],
  qin:[1,.33,.31,.095,.07,.15,.032,.04,.025],
  bass:[1,.63,.32,.18,.11,.06,.034],
  ring:[1,.065,.26,.08,.09,.03,.035],
  bell:[1,.63,.19,.11,.08,.05,.026],
};
const bronze = [1,2.006,2.71,3.984,5.42,6.815,8.12];
function pluck(kind, f, length, rand, push, bend) {
  const low = kind==='bass', dry = kind==='lute', bell = kind==='bell', harmonic = kind==='ring';
  const tail = low?.16:dry?.19:bell?2.65:harmonic?1.65:.42;
  const gate = bell || harmonic ? Math.max(.56,length) : length;
  const dur = Math.min(bell?4.8:3.5,gate+tail), n = Math.ceil(dur*rate);
  const loss = (low?1.4:dry?2.9:bell?.87:harmonic?1.08:1.9)*Math.sqrt(Math.max(.64,f/330));
  const att = bell?.018:harmonic?.009:low?.007:.0042;
  const a = new Float32Array(n);
  const wound = .000042+rand()*.000026, air = .75+.25*rand();
  strings[kind].forEach((amp,j) => {
    const ratio = bell?bronze[j]:(j+1)*(1+wound*j*j);
    const step = f*ratio/rate;
    if(step>.35) return;
    const drift = rand()*.09-.045;
    let gain = amp/(1+Math.pow(f*ratio/(dry?2800:2300),2.4));
    if(j>0) gain *= air;
    const fall = Math.exp(-loss*(1+j*(bell?.22:.4))/rate);
    const twin = !low && !dry && j<3 ? (bell?.26:.19):0;
    const spread = (1+(rand()-.5)*.006);
    for(let i=0; i<n && gain>.000012; i++) {
      const t = i/rate, phase = i*step+drift + ratio*(.046*ease(t/.036) + bend*f*.006*ease((t-.12)/.17));
      a[i] += gain*(twin ? (1-twin)*sin(phase)+twin*sin(phase*spread) : sin(phase));
      gain *= fall;
    }
  });
  let z=0, box=0;
  for(let i=0;i<n;i++) {
    const t=i/rate;
    if(t<.08) { z += .39*(rand()-.5-z); box += .1*(z-box); }
    const brush = t>=.08?0:(z-box)*(dry?.66:low?.16:.32)*Math.exp(-t*77);
    push((a[i]+brush)*ease(t/att)*ease((dur-t)/Math.min(dur*.58,tail)));
  }
}

function wind(kind, f, length, rand, push, bend) {
  const bow = kind==='silk', dur = length+(bow?.61:.1);
  const vibRate = 4.45+rand()*.92, sway=rand(), width=.003+rand()*.003;
  const attack = bow?Math.min(.48,length*.49):Math.min(.064,length*.23);
  const round = cut(3000), hiss = cut(900), roll = cut(f*3.2);
  let p=rand(),q=p+rand(),r=p+rand(),noise=0,body=0,edge=0;
  for(let i=0;i<dur*rate;i++) {
    const t=i/rate, s=t/dur, wave=sin(vibRate*t+sway+.06*sin(t));
    const v = wave*ease((t-.1)/.29);
    const air = ease(t/attack)*ease((dur-t)/(bow?.63:Math.min(.17,dur*.45)));
    const pressure = .83+.14*sin(s*.75-.13)+v*.044+.035*sin(t*2.32+sway);
    const leaning = bend*.058*(1-ease(t/.1)) - .005*(1-ease(t/.078))-.005*ease((s-.84)/.16);
    p += f/rate*(1+leaning+v*(bow?.0021:.0035));
    if(bow) {
      q += f/rate*(1+width+.0012*sin(4*t)); r += f/rate*(1-width+.0016*sin(4.8*t));
      const y=(sin(p)+sin(q)+sin(r))*.41+.19*(sin(p*2)+sin(r*2))+.105*(sin(q*3)+sin(p*3))+.071*sin(4*r)+.046*sin(5*q);
      push(y*pressure*air);
    } else {
      noise += round*(rand()*2-1-noise); body += hiss*(noise-body);
      const breath=(noise-body)*(.31+.55*(1-ease(t/.082)))*(1+.37*sin(p));
      const y=sin(p)+pressure*(.175*sin(2*p+.11)+.115*sin(3*p+.55)+.033*sin(4*p+.2));
      edge+=roll*(y-edge);
      push(air*(pressure*edge+breath));
    }
  }
}

function hit(kind,rand,push) {
  const [f,dur,loss,tone,grain] = {
    D:[74,.72,6.3,.98,.16], T:[121,.43,9.7,.76,.43], W:[504,.2,27,.66,.38],
    t:[178,.38,12,.57,.5], r:[353,.16,24,.11,.93], h:[0,.13,28,0,.91],
    H:[0,.44,10,0,.86], S:[0,1.25,2.6,0,.96],
  }[kind];
  const bright = !f || kind==='r', rub = kind==='S', fall = Math.exp(-loss/rate);
  const upper = cut(bright?6100:2550), lower = cut(bright?2700:360);
  let phase=0,amp=1,skin=0,stick=0;
  const tip = kind==='D'?1.14:.46;
  for(let i=0;i<dur*rate;i++) {
    const t=i/rate;
    phase+=f/rate*(1+tip*Math.exp(-t*62));
    skin+=upper*(rand()*2-1-skin); stick+=lower*(skin-stick);
    const knock = sin(phase)+.36*sin(phase*1.574)*amp+.28*sin(phase*2.14)*amp*amp;
    const attack = rub?.52:bright?.008:.0028;
    push(amp*ease(t/attack)*ease((dur-t)/.066)*(tone*knock+grain*(skin-stick)*(bright?1:amp**4)));
    amp*=fall;
  }
}

// Run the room into equilibrium on the previous lap. A scattered early return
// is followed by damped parallel combs and a short allpass diffusion section.
function room(dry, fx, side, beat, depth) {
  const n=dry.length, send=new Float32Array(n);
  const read = (src,i)=>src[i<0?i+n:i];
  const delays=[.018+side*.009,.052-side*.012,.082+side*.015,beat*(side?.75:1.5),beat*(side?2:2.25)].map(t=>Math.round(rate*t));
  for(let i=0;i<n;i++) {
    const input=fx[side],cross=fx[1-side];
    const bounce=.33*read(cross,i-delays[0])+.22*read(input,i-delays[1])-.17*read(cross,i-delays[2]);
    const echo=.32*read(cross,i-delays[3])+.14*read(input,i-delays[4]);
    dry[i]+=depth*(bounce+echo); send[i]=input[i]+bounce+echo;
  }
  let wet=new Float32Array(n);
  for(const d of [1471,1693,2027,2153,2467,2753]) {
    const length=d+side*83, ring=new Float32Array(length);
    const fb=10**(-3*length/(rate*(1.34+depth*.9)));
    let idx=0, low=0;
    for(let i=-rate*4;i<n;i++) {
      const previous=ring[idx]; low+=.38*(previous-low);
      ring[idx]=read(send,i)+fb*low;
      if(i>=0) wet[i]+=previous*.175;
      if(++idx===length) idx=0;
    }
  }
  for(const d of [607,457,293,193]) {
    const ring=new Float32Array(d+side*26); let idx=0;
    for(let i=-rate;i<n;i++) {
      const x=read(wet,i), z=ring[idx];
      const y=z-.63*x; ring[idx]=x+.63*y;
      if(i>=0) wet[i]=y;
      if(++idx===ring.length) idx=0;
    }
  }
  let rumble=0, air=0, glint=0;
  for(let i=-rate;i<n;i++) {
    const v=read(dry,i)+depth*read(wet,i);
    rumble+=.0032*(v-rumble); air+=.68*(v-rumble-air); glint+=.74*(air-glint);
    if(i>=0) dry[i]=glint;
  }
}

function save(title,lr,rand) {
  const size=lr[0].length*2, wav=Buffer.alloc(44+size*2);
  wav.write('RIFF'); wav.writeUInt32LE(36+size*2,4); wav.write('WAVEfmt ',8);
  wav.writeUInt32LE(16,16); wav.writeUInt16LE(1,20); wav.writeUInt16LE(2,22);
  wav.writeUInt32LE(rate,24); wav.writeUInt32LE(rate*4,28); wav.writeUInt16LE(4,32);
  wav.writeUInt16LE(16,34); wav.write('data',36); wav.writeUInt32LE(size*2,40);
  let energy=0,peak=0;
  for(const ch of lr) for(const val of ch) {energy+=val*val;peak=Math.max(peak,Math.abs(val));}
  if(!(energy>0)) throw Error('Invalid mix');
  // Ride the stereo pair together. The smooth cyclic envelope preserves narrow
  // attacks when the orchestration is dense without widening the center image.
  const head=.708, target=.1122, raw=peak/Math.sqrt(energy/size);
  const len=size/2, hop=220, bins=Math.ceil(len/hop);
  const power=new Float64Array(bins), envelope=new Float64Array(bins);
  for(let i=0;i<len;i++) {
    const j=Math.floor(i*bins/len);
    power[j]+=lr[0][i]**2+lr[1][i]**2;
    envelope[j]=Math.max(envelope[j],Math.abs(lr[0][i]),Math.abs(lr[1][i]));
  }
  const curve=envelope.map((x,j)=>{
    for(let d=-17;d<=17;d++) x=Math.max(x,envelope[(j+d+bins)%bins]*ease(1-Math.abs(d)/18));
    return (x/peak)**3;
  });
  let strength=0;
  for(let step=0;step<8;step++) {
    let p=0,e=0;
    for(let j=0;j<bins;j++) {
      const a=1+strength*curve[j];
      p=Math.max(p,envelope[j]*a); e+=power[j]*a*a;
    }
    strength=Math.max(-.46,Math.min(1.05,(1+strength)*head/target*Math.sqrt(e/size)/p-1));
  }
  energy=0; peak=0;
  for(let i=0;i<len;i++) {
    const x=i*bins/len-.5, j=Math.floor(x), t=ease(x-j);
    const a=1+strength*(curve[(j+bins)%bins]*(1-t)+curve[(j+1)%bins]*t);
    const l=lr[0][i]*=a,r=lr[1][i]*=a;
    peak=Math.max(peak,Math.abs(l),Math.abs(r)); energy+=l*l+r*r;
  }
  const gain=Math.min(target/Math.sqrt(energy/size),head/peak);
  let max=0, sum=0;
  for(let i=0;i<size;i++) {
    const y=lr[i%2][i>>1]*gain;
    max=Math.max(max,Math.abs(y)); sum+=y*y;
    wav.writeInt16LE(Math.round(y*32767+rand()-rand()),44+i*2);
  }
  mkdirSync(out,{recursive:true}); writeFileSync(`${out}/${title}.wav`,wav);
  console.log(`${title} ${(size/rate/2).toFixed(2)}s · rms ${db(Math.sqrt(sum/size)).toFixed(2)} · peak ${db(max).toFixed(2)} · raw crest ${db(raw).toFixed(1)}`);
}

const rack={
  x:['xiao',.52,.67], q:['qin',.57,.57], l:['lute',.49,.39],
  g:['ring',.36,.88], b:['bass',.4,.13], s:['silk',.19,.73], c:['bell',.39,.97],
};
const kit={D:.53,T:.47,t:.38,W:.31,r:.39,h:.28,H:.26,S:.68};
export function render(id, bpm, width, chords, depth=.76, feel=0) {
  const harmony=chords.trim().split('|').map(bar=>bar.trim().split(/\s+/).map(note));
  const bars=harmony.length, n=Math.round(30/bpm*bars*width*rate);
  const make=()=>[new Float32Array(n),new Float32Array(n)], dry=make(), fx=make();
  let seed=id.split('').reduce((p,c)=>Math.imul(p+c.charCodeAt(0),97),123);
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const active=process.argv.length===2 || process.argv.slice(2).includes(id);
  const emit=(key,pitch,start,duration,amp,pan,bend=0)=>{
    if(!active||process.argv.includes('--check')) return;
    const drum=key in kit;
    const [kind,level,send]=drum?[key,kit[key],key==='D'?.19:.46]:rack[key];
    const scale=n/(bars*width), sec=duration*scale/rate;
    const offset=start%2===1 ? feel:0;
    let index=(Math.round((start+offset)*scale+(rand()-.5)*rate*(drum?.007:.021))+n)%n;
    const tilt=(pan+.072*(rand()-.5)+1)*.25*tau/2;
    const volume=amp*level*(.939+.11*rand());
    const left=Math.cos(tilt)*volume, right=Math.sin(tilt)*volume;
    const push=y=>{
      dry[0][index]+=left*y; dry[1][index]+=right*y;
      fx[0][index]+=left*y*send; fx[1][index]+=right*y*send;
      if(++index===n) index=0;
    };
    const f=440*2**((pitch-69)/12)*(1+.0016*(rand()-.5));
    if(drum) hit(kind,rand,push);
    else if(kind==='silk'||kind==='xiao') wind(kind,f,sec,rand,push,bend);
    else pluck(kind,f,sec,rand,push,bend);
  };
  // Lanes supplied as indexed picking cells (digits refer to the bar voicing),
  // kit cells or a fully spelled melody. A slash subdivides an eighth note.
  const lane=(key,pan,volume,pattern,start=0,span=bars-start,transpose=0)=>{
    const pitches=typeof pattern==='string';
    const cells=pitches?pattern.trim().split('|'):pattern;
    if(pitches) span=cells.length;
    if(span+start>bars) throw Error(`${id}: too many bars`);
    for(let j=0;j<span;j++) {
      const number=j+start, raw=cells[j%cells.length].trim();
      if(raw==='.') continue;
      const slots=pitches?raw.split(/\s+/):raw.split('');
      if(slots.length!==width) throw Error(`${id}/${key} bar ${number+1}: ${raw} (${slots.length}/${width})`);
      for(let i=0;i<width;i++) {
        if(slots[i]==='.'||slots[i]==='-') continue;
        let hold=1;
        while(slots[i+hold]==='-') hold++;
        const parts=slots[i].split('/');
        parts.forEach((val,k)=>{
          const onset=number*width+i+k/parts.length;
          const len=(k===parts.length-1?hold-1:0)+1/parts.length;
          const v=volume*(i===0?1.05:i%2?.87:.98)*(k<parts.length-1?.78:1);
          if(key==='*') {
            if(!(val in kit)) throw Error(val);
            return emit(val,36,onset,len,v,pan);
          }
          const p=pitches?note(val.replace('~','')):harmony[number][Number(val)];
          if(!Number.isFinite(p)) throw Error(`${id} bar ${number+1}: ${val}`);
          emit(key,p+transpose,onset,len*(key==='x'?.97:1),v,pan,val.includes('~')?-1:0);
        });
      }
    }
  };
  const finish=()=>{
    if(!active||process.argv.includes('--check')) return;
    for(let i=0;i<2;i++) room(dry[i],fx,i,30/bpm,depth);
    save(id,dry,rand);
  };
  return [lane,finish];
}
