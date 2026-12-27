// 晴空铃旅 / a little circular stereo orchestra. No sample bank or dependencies.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
const out = fileURLToPath(new URL('../../../../tmp/p4-scorea/', import.meta.url));
const H=44100, PI=Math.PI, {exp,abs,min,max,sqrt,round}=Math;
const lut = Float64Array.from({length:65536},(_,i)=>Math.sin(i*PI/32768));
const sin = x=>lut[(x*65536)&65535];
const pitch = p=>440*2**((p-69)/12);
const note = s=>typeof s==='number'?s:12*(1+Number(s.at(-1)))+{C:0,D:2,E:4,F:5,G:7,A:9,B:11}[s[0]]+(s.includes('#')?1:s.includes('b')?-1:0);
const pnames = s=>s.split(' ').map(note);
const waves = {
  // Gentle air over a rounded pulse, with a slow vibrato after the tongue.
  pip:(p,t)=>{p+=.008*sin(5.3*t)*min(1,4*t);return .91*sin(p)+.17*sin(2*p)+.26*sin(3*p)+.065*sin(5*p)+.04*sin(7*p);},
  air:(p,t)=>{p+=.014*sin(4.8*t)*min(1,3*t);return .84*sin(p)+.115*sin(p*2)+.037*sin(p*3)+.165*sin(p*1.005);},
  reed:(p,t)=>.74*sin(p)+.23*sin(p*1.996)+.28*sin(p*3)+.21*sin(p*1.006)+.08*sin(p*4.003)+.07*sin(p*5),
  veil:(p,t)=>.5*sin(p*.996)+.4*sin(p*1.004)+.15*sin(2*p)+.075*sin(p*2.993)+.06*sin(p*4.009),
  wood:(p,t)=>exp(-5.3*t)*(sin(p)+.095*sin(2*p)+.42*exp(-28*t)*sin(4.005*p)+.112*exp(-65*t)*sin(9.2*p)),
  bell:(p,t)=>exp(-3.6*t)*(sin(p)+.17*sin(2.002*p)+.29*exp(-7*t)*sin(2.72*p)+.16*exp(-13*t)*sin(4.103*p)+.08*sin(.997*p)),
  lute:(p,t)=>exp(-2.65*t)*(sin(p)+.37*exp(-3*t)*sin(2.001*p)+.19*sin(3.004*p)+.11*exp(-5*t)*sin(5.02*p)),
  round:(p,t)=>.86*sin(p)+.23*sin(2*p)+.14*exp(-4*t)*sin(3*p)+.04*sin(4*p),
  bow:(p,t)=>.78*sin(p)+.32*sin(2*p)+.24*sin(3*p)+.14*sin(4*p)+.13*sin(5*p)+.1*sin(6*p)+.12*sin(1.003*p)
};
// Attack, release in seconds and fixed room send.
const env={pip:[.013,.115,.17],air:[.035,.20,.28],reed:[.023,.14,.18],veil:[.20,.42,.30],wood:[.0028,.11,.16],bell:[.003,.32,.34],lute:[.005,.13,.19],round:[.01,.053,.022],bow:[.035,.11,.12]};

export function orchestra(id,bpm,bars,beats=4,swing=0){
  const q=60/bpm,n=round(H*q*beats*bars), at=b=>round((b+swing*sin(.5*b)**2)*n/(beats*bars));
  let seed = [...id].reduce((a,c)=>a*31+c.charCodeAt(0),5)>>>0;
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const buf=()=>new Float32Array(n), L=buf(), R=buf(), room=buf();
  function play(inst,b,key,length,amp,pan=0){
    const drum=!waves[inst], f=drum?0:pitch(note(key));
    if(!Number.isFinite(f+length+amp+b+pan))throw Error(`${id}: ${inst}, ${key} on ${b}`);
    let [a,r,wet]=env[inst]??[.001,.01,.095];
    let dur=drum?length:max(.025,(at(b+length)-at(b))/H), count=round((dur+r)*H);
    let pos=(at(b)+round((rand()-.5)*H*.007)+n)%n;
    amp*=1+(rand()-.5)*.09;
    const left=amp*sqrt(1-pan),right=amp*sqrt(1+pan), wave=waves[inst];
    let lo=0,hi=0;
    for(let i=0;i<count;i++){
      const t=i/H;
      let v;
      if(!drum)v=wave(t*f,t)*(.84+.16*exp(-6*t));
      else{
        const noise=rand()*2-1;
        lo+=.4*(noise-lo);hi+=.75*(noise-hi);
        switch(inst){
          case 'k': v=(sin(57*t+1.9*(1-exp(-47*t)))+.16*sin(114*t))*exp(-13*t)+.24*lo*exp(-86*t); break;
          case 's': v=.52*sin(175*t+.44*(1-exp(-71*t)))*exp(-30*t)+(hi-lo+.3*lo)*exp(-20*t)*2.35; break;
          case 't': v=sin(115*t+.75*(1-exp(-31*t)))*exp(-16*t)+.27*lo*exp(-45*t);break;
          case 'c': v=(sin(523*t)+.45*sin(872*t)+lo)*exp(-58*t);break;
          case 'h': case 'o': v=(hi-lo)*2.25*exp(-(inst==='o'?14:51)*t);break;
          default:throw Error(inst);
        }
      }
      v*=min(1,t/a)*min(1,max(0,(dur+r-t)/r))**2;
      L[pos]+=left*v;R[pos]+=right*v;room[pos]+=v*amp*wet;
      if(++pos===n)pos=0;
    }
  }
  function hit(type,b,gain=1){
    const [dur,amp,pan]={k:[.38,.33,0],s:[.26,.21,.08],t:[.31,.25,-.22],h:[.091,.066,.42],o:[.33,.065,-.35],c:[.095,.114,-.35]}[type];
    play(type,b,null,dur,gain*amp,pan);
  }
  function bounce(){
    // Prime a bank of damped cross echoes with the preceding lap before mixing.
    for(const [sec,level,fb,ch] of [[.031,.31,.32,L],[.046,.33,.41,R],[.064,.21,.54,R],[.091,.26,.50,L],[.137,.23,.57,R],[.123,.24,.61,L],[q*.75,.38,.26,L],[q*.5,.29,.25,R]]){
      const tap=new Float32Array(round(sec*H));let j=0,lp=0;
      for(let i=-round(4*H);i<n;i++){
        const x=tap[j];lp+=.32*(x-lp);
        tap[j]=room[i<0?n+i:i]+fb*lp;
        if(++j===tap.length)j=0;
        if(i>=0)ch[i]+=lp*level;
      }
    }
    let energy=0,peak=0;
    for(let i=0;i<n;i++){
      energy+=L[i]*L[i]+R[i]*R[i];peak=max(peak,abs(L[i]),abs(R[i]));
    }
    const scale=.1122/sqrt(energy/(2*n)), cap=.708;
    const shape=x=>abs(x)<.47?x:Math.sign(x)*(.47+(cap-.47)*Math.tanh((abs(x)-.47)/(cap-.47)));
    // Smoothly shape the highest peaks only; keep the beds level across scenes.
    const top=shape(peak*scale);
    const soft=x=>{const v=shape(x);return v*(1+(cap/top-1)*(v/top)**4);};
    const wav=Buffer.alloc(44+n*4);
    wav.write('RIFF');wav.writeUInt32LE(n*4+36,4);wav.write('WAVEfmt ',8);wav.writeUInt32LE(16,16);
    wav.writeUInt16LE(1,20);wav.writeUInt16LE(2,22);wav.writeUInt32LE(H,24);wav.writeUInt32LE(H*4,28);
    wav.writeUInt16LE(4,32);wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(n*4,40);
    for(let i=0;i<n;i++){
      wav.writeInt16LE(round(32767*soft(scale*L[i])),44+4*i);
      wav.writeInt16LE(round(32767*soft(scale*R[i])),46+4*i);
    }
    fs.mkdirSync(out,{recursive:true});fs.writeFileSync(out+id+'.wav',wav);
    console.log(id,(n/H).toFixed(2),'sec, peak', (20*Math.log10(soft(peak*scale))).toFixed(1),'dBFS');
  }
  // Each column is an eighth; tie with -, dot for breath. 16th notes split with '/'.
  function line(inst,phrase,gain=.21,pan=.06,start=0,gate=.87){
    let b=start;
    for(const bar of phrase.split('|')){
      const pulse=bar.trim().split(/\s+/);
      if(pulse.length!==beats*2)throw Error(`${id}: ${b} ${bar}`);
      let pending;
      const flush=()=>{if(pending)play(inst,pending.b,pending.p,pending.d*gate,pending.v*gain,pan);pending=null;};
      for(const step of pulse){
        const parts=step.split('/'),d=.5/parts.length;
        for(const p of parts){
          if(p==='-')pending.d+=d;
          else{flush();if(p!=='.')pending={b,d,p,v:b%beats===0?1.06:b%1===0?1:.88};}
          b+=d;
        }
      }
      flush();
    }
  }
  function arrange(harmony,fn){
    const chart=harmony.split('|').map(x=>pnames(x.trim()));
    if(chart.length!==bars)throw Error(id+' missing bar');
    chart.forEach(([root,...ch],i)=>{
      const b=i*beats;
      const bass=(t,d,shift=0,v=1)=>play('round',t+b,root+shift,d,.205*v);
      const pick=(inst,t,j,d,v,pan=-.28)=>play(inst,b+t,ch[j%ch.length]+12*Math.floor(j/ch.length),d,v,pan);
      const stack=(inst,t,d,v,pan=.23)=>ch.forEach((p,j)=>play(inst,b+t+.012*j,p,d,v,pan-(.5-j/ch.length)*.25));
      const kit=s=>[...s].forEach((k,j)=>{if(k!=='.')hit(k,b+j*beats/s.length);});
      fn({i,b,bass,pick,stack,kit,ch,root});
    });
  }
  return {play,line,arrange,hit,bounce};
}
