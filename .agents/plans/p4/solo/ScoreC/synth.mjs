// Red Iron Afterglow · standalone, deterministic stereo synthesizer. No sample inputs.
import {writeFileSync} from 'node:fs';
export const SR=44100;
const tau=2*Math.PI, sin=Math.sin, exp=Math.exp, tanh=Math.tanh, min=Math.min;
const db=x=>20*Math.log10(x), rms=a=>Math.sqrt(a.reduce((s,v)=>s+v*v,0)/a.length);
const hz=n=>440*2**((n-69)/12);
function random(seed){return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)}
const arr=n=>new Float32Array(n);
function wave(partials){
  const a=arr(4097); let power=0;
  for(let k=0;k<partials.length;k++){
    const gain=partials[k];power+=gain*gain;
    for(let i=0;i<=4096;i++)a[i]+=sin(tau*(k+1)*i/4096)*gain;
  }
  return a.map(x=>x/Math.sqrt(power));
}
const lookup=(a,p)=>{let y=4096*(p-Math.floor(p)), j=y|0; return a[j]+(a[j+1]-a[j])*(y-j)};
const waves={
 flute:wave([1,.16,.11,.04,.035]), reed:wave([1,.21,.41,.1,.15,.08,.05,.05,.04]),
 brass:wave([1,.52,.31,.21,.14,.06,.11,.045,.026]), string:wave([1,.27,.16,.2,.12,.08,.06,.04,.024,.021]),
 pulse:wave([1,.47,-.16,-.31,-.16,.07,.14,.069,-.06,-.078,.015,.04]),
 pick:wave([1,.6,.33,.28,.1,.07,.23,.21,.15,.08,.07,.022,.025,.046,.03,.023,.01]),
};
// A moving vowel chord: formants stay put as the fundamental moves.
const vowels=new Map();
function vowel(n){
 if(!vowels.has(n)){
  let f=hz(n),p=[];
  for(let k=1;k<=Math.min(32,6400/f);k++){
   const at=(c,w)=>exp(-(((k*f-c)/w)**2));
   p.push((.88+.95*at(490,135)+1.45*at(950,195)+.9*at(2520,300))/k);
  }
  vowels.set(n,wave(p));
 }
 return vowels.get(n);
}
const kitCache=new Map();
function drum(name,variant){
 const id=name+variant;
 if(kitCache.has(id))return kitCache.get(id);
 const rand=random(954321+variant*71+name.charCodeAt(0)*23), pitch=.988+.024*rand();
 const length={kick:.46,snare:.47,rim:.23,hat:.115,open:.35,shake:.19,crash:1.8,ride:.9,low:.72,mid:.58,hi:.45,clap:.33}[name];
 if(!length)throw Error('Unknown drum '+name);
 const out=arr(Math.round(SR*length));let lp=0, hp=0, air=0, wire=0;
 for(let i=0;i<out.length;i++){
  const t=i/SR,u=t*tau*pitch, noise=2*rand()-1;
  lp+=.093*(noise-lp);hp+=.58*(noise-hp);air+=.82*(noise-air);wire+=.32*((noise-hp)-wire);
  const band=hp-lp, hiss=noise-air;let x=0;
  if(name==='kick'){
    const p=2*Math.PI*(52*t+1.32*(1-exp(-57*t))+.52*(1-exp(-310*t)));
    x=tanh(1.53*sin(p)+.27*sin(2.02*p)*exp(-17*t))*exp(-10*t)+.53*band*exp(-145*t);
  } else if(name==='snare'){
    x=.66*sin(178*u+1.68*(1-exp(-82*t)))*exp(-19*t)+.33*sin(332*u)*exp(-25*t)
      +(.93*band+1.08*wire+.26*hiss)*exp(-13.1*t)*(.86+.23*sin(86*u))+.38*noise*exp(-140*t);
  } else if(name==='rim')x=(sin(482*u)+.7*sin(876*u)+.6*noise)*exp(-64*t)+.36*band*exp(-25*t);
  else if(name==='clap'){
    let r=Math.max(0,1-t%0.011/.011);
    x=band*((t<.033?r*1.33:0)+.88*exp(-14*t))+.4*wire*exp(-17*t);
  } else if(name==='low'||name==='mid'||name==='hi'){
    const f={low:87,mid:121,hi:158}[name],p=f*u+1.48*(1-exp(-57*t));
    x=(.85*sin(p)+.31*sin(1.56*p)*exp(-5*t)+.16*sin(2.53*p)*exp(-12*t))*exp(-8*t)+.58*band*exp(-61*t);
  } else {
    const metal=sin(5244*u+.87*sin(3651*u))+sin(7330*u+1.4*sin(1294*u))+sin(9314*u);
    const rate={hat:53,open:14,ride:6.8,shake:29,crash:3.4}[name];
    x=(2.12*hiss+.38*wire+.084*metal+.17*(name==='crash'?band:0))*exp(-rate*t);
    if(name==='ride')x+=.18*sin(2580*u)*exp(-8*t);
    if(name==='shake')x*=min(1,t*53)*1.53;
  }
  out[i]=x*min(1,(i+1)/24,(out.length-i)/480);
 }
 kitCache.set(id,out);return out;
}
const envelope={
 bass:[.004,.035], cho:[.23,.34], drive:[.003,.05], keys:[.005,.26], bell:[.003,.56],
 steel:[.002,.12],marimba:[.003,.17],flute:[.044,.14],reed:[.019,.09],brass:[.022,.095],
 string:[.068,.19],pulse:[.012,.062],
};
export class Mix{
 constructor(bpm,beats,seed,space){
   this.sec=60/bpm;this.n=Math.round(SR*this.sec*beats);this.rand=random(seed);
   this.main=arr(2*this.n);this.room=arr(2*this.n);this.delay=arr(2*this.n);
   this.space=space;this.bed=arr(2*this.n);this.duck=arr(this.n).fill(1);
 }
 offset(beat,late){return (this.n+Math.round(SR*(beat*this.sec+late)))%this.n}
 hit(name,at,level,pan=0,late=0){
   const v=drum(name,Math.floor(7*this.rand()));
   let j=this.offset(at,late), gl=level*Math.sqrt(1-pan),gr=level*Math.sqrt(1+pan);
   const send={kick:.045,snare:.3,rim:.28,clap:.36,crash:.24}[name]??.16;
   for(let i=0;i<v.length;i++){
      const x=v[i];this.main[2*j]+=x*gl;this.main[2*j+1]+=x*gr;
      this.room[2*j]+=x*gl*send;this.room[2*j+1]+=x*gr*send;
      if(name==='kick'&&i<9000)this.duck[j]=min(this.duck[j],1-.31*level*min(i/78,1)*exp(-i/3000));
      if(++j===this.n)j=0;
   }
 }
 note(name,note,at,len,level,pan=0,late=0,echo=0){
   if(!Number.isFinite(note)||!Number.isFinite(level)||!Number.isFinite(len))throw Error([name,note,at,len,level]);
   const fr=hz(note),f=fr/SR,w=tau*f,[a,r]=envelope[name],g=this.sec*len;
   const attack=min(.49*g,a),N=Math.round(SR*(g+r));
   const gl=level*Math.sqrt(1-pan),gr=level*Math.sqrt(1+pan);
   let j=this.offset(at,late), lpf=0,lpf2=0;
   const v=this.rand(),start=this.rand(), vib=4.65+v*.83;
   const tone=waves[name]??(name==='cho'?vowel(note):waves.pick);
   const send={bass:.018,cho:.33,drive:.134,bell:.38,steel:.22,keys:.27}[name]??.24;
   const bus=echo>0?this.main:this.bed;
   for(let i=0;i<N;i++){
     const t=i/SR,p=w*i,h=f*i;
     const env=t<attack?t/attack:t<g?1:((N-i)/(SR*r))**2;
     let x;
     switch(name){
      case 'cho':{
       const motion=.063*sin(v*tau+4.4*t);
       x=(.62*lookup(tone,h*.9974+start+motion)+.54*lookup(tone,h*1.003+v-motion)+.36*lookup(tone,h+start+.22))*(.86+.14*sin(3.4*t+v*9));break;
      }
      case 'bass':{
       const q=p+1.26*(1-exp(-46*t));
       x=tanh(1.2*sin(q+(.21+.55*exp(-16*t))*sin(2*q))+.29*sin(2*q)+.07*sin(5*q))* (.88+.16*exp(-16*t));break;
      }
      case 'drive':{
       const z=h+.074*(1-exp(-81*t));
       const y=lookup(tone,z)+.58*lookup(tone,z*1.498+v*.3)+.24*lookup(tone,2.007*z);
       lpf+=(tanh(y*2.3)-lpf)*.42;lpf2+=(lpf-lpf2)*.41;
       x=lpf2*(.62+.38*exp(-31*t))*exp(-.72*t);break;
      }
      case 'steel':x=(.86*lookup(tone,h+.012*sin(31*t))+.27*lookup(tone,1.003*h+.1))*exp(-3.23*t);break;
      case 'marimba':x=(sin(p)+.34*sin(p*4.03)*exp(-18*t)+.16*sin(p*7.89)*exp(-50*t))*exp(-7*t);break;
      case 'keys':x=(sin(p+(.18+.82*exp(-8*t))*sin(2.001*p))+.23*sin(2.005*p)+.075*sin(p*5.01)*exp(-10*t))*exp(-1.14*t);break;
      case 'bell':x=(sin(p)+.34*sin(p*2.01)*exp(-1.8*t)+.34*sin(p*3.965)*exp(-4*t)+.17*sin(p*5.36)*exp(-10*t))*exp(-1.92*t);break;
      default:{
       const z=h-(.005+.008*v)*fr*.029*(1-exp(-t/.029)) + fr*.000123*min(1,Math.max(0,t-.08)*5)*sin(tau*t*vib);
       x=(.84*lookup(tone,z)+.29*lookup(tone,z*1.002+.035))*(.83+.17*exp(-t*9)+.057*sin(t*6+start));break;
      }
     }
     x*=env;
     bus[2*j]+=x*gl;bus[2*j+1]+=x*gr;
     this.room[2*j]+=x*gl*send;this.room[2*j+1]+=x*gr*send;
     if(echo){this.delay[2*j]+=x*gl*echo;this.delay[2*j+1]+=x*gr*echo}
     if(++j===this.n)j=0;
   }
 }
 effects(){
   const {main:x,n,bed,duck,delay,room}=this;
   for(let j=0;j<n*2;j++)x[j]+=bed[j]*duck[j>>1];
   // Three reflections timed to dotted eighths, crossed left/right.
   for(let k=1;k<=3;k++){
     let p=2*(n-Math.round(SR*this.sec*k*.75)),a=.34**(k-1);
     const l=k%2?.58:1.22,r=k%2?1.22:.58;
     for(let j=0;j<x.length;j+=2){
       x[j]+=delay[p+1]*a*l;x[j+1]+=delay[p]*a*r;
       room[j]+=delay[p+1]*a*l*.32;room[j+1]+=delay[p]*a*r*.32;
       if((p+=2)===x.length)p=0;
     }
   }
   // A bank of damped combs. Pre-roll by the last 3.5 s for a periodic state.
   const hall=arr(2*n);
   for(const [idx,ms] of [31.1,36.8,41.9,45.7,50.7,54.7,59.2,64.4].entries()){
     const c=idx%2,d=Math.round(SR*ms/1000),ring=arr(d),fb=10**(-.003*ms/1.58);
     let y=0,p=0;
     for(let j=-Math.round(SR*3.5);j<n;j++){
       const q=j<0?j+n:j;
       y+=.38*(ring[p]-y);
       ring[p]=room[q*2+c]+.27*room[q*2+1-c]+y*fb;
       if(j>=0)hall[j*2+c]+=y*.25;
       if(++p===d)p=0;
     }
   }
   for(let c=0;c<2;c++){
     for(const d of [193+26*c,347+72*c,521-33*c]){
       const ring=arr(d);let p=0;
       for(let j=-Math.round(SR*.7);j<n;j++){
          const q=(j<0?j+n:j)*2+c,z=ring[p]-.61*hall[q];ring[p]=hall[q]+.61*z;
          if(j>=0)hall[q]=z;
          if(++p===d)p=0;
       }
     }
     let hp=0,lp=0;
     for(let j=-SR;j<n;j++){
       const q=(j<0?j+n:j)*2+c,z=x[q]+hall[q]*this.space;
       hp+=.00285*(z-hp);lp+=.84*(z-hp-lp);
       if(j>=0)x[q]=lp;
     }
   }
 }
 save(path){
  this.effects();
  const a=this.main, b=Buffer.alloc(44+2*a.length);
  const raw=rms(a),pk=a.reduce((s,v)=>Math.max(s,Math.abs(v)),0);
  if(!Number.isFinite(raw)||raw===0)throw Error('Invalid mix');
  // Restore 16 dB of crest with a linked, periodic 8 ms envelope. The quieter
  // parts stay linear, and a narrow soft knee protects the loudest attacks.
  const target=10**(-19/20),top=10**(-3/20),knee=top*.91;
  const high=Math.max(0,1.039*top*raw/(target*pk)-1);
  if(high>0){
   const e=arr(this.n),decay=Math.exp(-1/(.008*SR));
   let v=0;
   for(let i=-SR;i<this.n;i++){
     const j=i<0?i+this.n:i;
     v=Math.max(v*decay,Math.abs(a[j*2]),Math.abs(a[j*2+1]));
     if(i>=0)e[j]=v;
   }
   v=0;
   for(let i=this.n+SR-1;i>=0;i--){
     const j=i%this.n;
     v=Math.max(v*decay,e[j]);
     if(i>=this.n)continue;
     const boost=1+high*Math.max(0,(v/pk-.55)/.45)**2;
     a[2*j]*=boost;a[2*j+1]*=boost;
   }
  }
  const soft=x=>Math.abs(x)<=knee?x:Math.sign(x)*(knee+(top-knee)*tanh((Math.abs(x)-knee)/(top-knee)));
  let gain=target/raw;
  for(let pass=0;pass<2;pass++){
   let sum=0;for(let j=0;j<a.length;j++)sum+=soft(a[j]*gain)**2;
   gain*=target/Math.sqrt(sum/a.length);
  }
  b.write('RIFF');b.writeUInt32LE(b.length-8,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);
  b.writeUInt16LE(1,20);b.writeUInt16LE(2,22);b.writeUInt32LE(SR,24);b.writeUInt32LE(SR*4,28);
  b.writeUInt16LE(4,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(a.length*2,40);
  // Place the cut just before beat one at a quiet point common to L and R.
  // A cyclic rotation preserves all samples and plays through with no fades.
  let start=0,best=Infinity;
  for(let i=a.length-1200;i<a.length;i+=2){
    const jump=Math.max(Math.abs(a[i]-a[i-2]),Math.abs(a[i+1]-a[i-1]));
    const cost=9*jump+Math.max(Math.abs(a[i]),Math.abs(a[i+1]));
    if(cost<best){best=cost;start=i}
  }
  for(let j=0;j<a.length;j++){
    const x=soft(a[(j+start)%a.length]*gain);
    b.writeInt16LE(Math.round(x*32767+this.rand()-this.rand()),44+j*2);
  }
  writeFileSync(path,b);
  return `${(this.n/SR).toFixed(3)} s  pk ${db(soft(pk*(1+high)*gain)).toFixed(2)} dBFS  raw crest ${db(pk/raw).toFixed(1)} dB`;
 }
}
