import {Mix} from './synth.mjs';
import {scores} from './scores.mjs';
import {fileURLToPath} from 'node:url';
import {mkdirSync} from 'node:fs';
const out=new URL('../../../../tmp/p4-scorec/',import.meta.url);
mkdirSync(out,{recursive:true});
const pc={C:0,D:2,E:4,F:5,G:7,A:9,B:11};
const tone=(k,a)=>pc[k.toUpperCase()]+(a==='#'?1:a==='-'?-1:0);
const parts={'':[0,4,7,12],m:[0,3,7,12],m7:[0,3,7,10],M:[0,4,7,11],7:[0,4,7,10],s:[0,5,7,10],2:[0,2,7,12],6:[0,4,7,9],x:[0,3,6,10]};
function chord(symbol){
 const [,k,a,kind]=symbol.match(/^([A-G])([#-]?)(.*)$/), root=28+(tone(k,a)+8)%12;
 const iv=parts[kind]; if(!iv)throw Error(symbol);
 return {root,notes:iv.map(i=>root+i+24).map(n=>n>72?n-12:n).sort((a,b)=>a-b),third:iv[1]};
}
function melody(s){
 const notes=[];let t=0;
 for(const [,k,a,d] of s.matchAll(/([a-gA-G.])([#-,]?)([0-9]?)/g)){
   const len=Number(d||1)*.5;
   if(k!=='.')notes.push([60+tone(k,a)+(k.toLowerCase()===k?12:0)-(a===','?12:0),t,len]);
   t+=len;
 }
 return [notes,t];
}
const patterns={
 // Bass and guitar figures use a sixteenth-note grid. Notes ring until the next stroke.
 b:[0,.96],o:[12,.76],f:[7,.74],t:[null,.8],u:[10,.63],g:[-1,.58],
 p:[0,1],q:[0,.61],r:[0,.84],
};
function grid(s,fn){
 let offset;
 for(let i=s.length-1;i>=0;i--){if(s[i]==='.')continue;
   if(s[i]!=='_')fn(s[i],i*.25,((offset??s.length)-i)*.25);
   offset=i;
 }
}
function render(id,s){
 const changes=s.ch.trim().split(/\s+/).map(chord), bars=changes.length,beats=s.beats??4;
 const leads=s.song.split('|').map(melody);
 if(leads.length!==bars)throw Error(`${id} bars ${bars} vs ${leads.length}`);
 const mix=new Mix(s.bpm,bars*beats,10987+s.bpm,s.space??1.1);
 const play=mix.note.bind(mix),hit=mix.hit.bind(mix), feel=(d=.008)=>(mix.rand()-.5)*d;
 const [level,amp,pad,keys]=s.mix;
 const step=(b,t)=>b*beats+t+(t%1===.5?(s.swing??0):0);
 const row=(p,b)=>p.split('|')[b%p.split('|').length];
 for(let b=0;b<bars;b++){
   const {root,notes,third}=changes[b],sec=b>=bars/2, time=b*beats;
   const [phrase,span]=leads[b];if(span>beats)throw Error(`${id} bar ${b+1}: ${span}`);
   const end=(b+1)%(bars/2)===0, emph=b===0||b===bars/2;
   const [base,gtr,kick,snr,hat,fig]=[s.bass,s.gtr,s.k,s.s,s.h,s.arp].map(v=>row(v,b));
   for(const p of [base,gtr,kick,snr,hat,fig])if(p.length>beats*4)throw Error(`${id} long ${p}`);
   const power=level*(sec?1:.92);
   grid(kick,(a,t)=>hit('kick',step(b,t),power*(a==='k'?1:.71),0,feel(.003)));
   grid(snr,(a,t)=>{
     const name={s:'snare',r:'rim',c:'clap',l:'low',m:'mid',i:'hi',g:'snare'}[a];
     hit(name,step(b,t),power*(a==='g'?.27:a==='r'?.48:.89),a==='l'?.32:-.12,.006+feel());
     if(sec&&amp>.16&&a==='s')hit('clap',step(b,t),power*.28,.19,.018);
   });
   grid(hat,(a,t)=>hit(({h:'hat',x:'hat',o:'open',r:'ride',a:'shake'})[a],step(b,t),power*(a==='x'?.18:a==='h'?.34:.26),-.39,feel(.014)));
   if(emph&&level>.25)hit('crash',time,power*.33,.48);
   if(end&&level>.25){
     for(const [i,d] of (sec?['hi','mid','low']:['snare','low']).entries())hit(d,time+beats-.75+i*.25,power*(.43+i*.1),-.31+.31*i);
   }
   grid(base,(a,t,len)=>{
     const [delta,gain]=patterns[a];
     play('bass',root+(delta??third),step(b,t),len*.9,(.195+.17*level)*gain,0,feel(.004));
   });
   grid(gtr,(a,t,len)=>{
     const [_,gain]=patterns[a],at=step(b,t),gate=a==='p'?len*.91:a==='r'?len*.63:Math.min(len*.72,.265);
     play('drive',root+12-.049,at,gate,amp*gain*(sec?1:.87),-.69,feel(.01));
     play('drive',root+12+.043,at,gate,amp*gain*(sec?.89:.75),.69,.011+feel(.01));
   });
   for(const [i,n] of notes.entries()){
     play('cho',n,time-.03,beats-.02,pad*(sec?1.09:.93),[-.38,.56,-.59,.31][i],feel(.035));
     if(keys>0)play('keys',n,time,beats*.69,keys,.29,.017*i);
   }
   grid(fig,(a,t,len)=>{
     const i=+a;
     play(s.pick,notes[i%4]+12*Math.floor(i/4),step(b,t),Math.min(1.22,len*1.61),s.pluck*(t%1===0?1:.83),s.pan??-.36,feel(.016),.088);
   });
   const voice=s.voices[sec?1:0];
   for(const [i,[n,t,d]] of phrase.entries()){
     const at=step(b,t), vel=(i===0?1:.9)*(d>=1?1:.88)*s.vol, gate=d*(d>=1?.95:.83);
     play(voice,n,at,gate,vel,.05,.006+feel(.014),s.echo??.19);
     if(sec&&d>=1){
       play(s.double??'string',n-12,at,gate,vel*.47,-.22,.021,.082);
       if(s.answers)play(s.answers,n,at+Math.min(d*.75,.75),d*.49,vel*.29,.53,.04,.23);
     }
   }
 }
 console.log(id,mix.save(fileURLToPath(new URL(id+'.wav',out))));
}
const ids=process.argv.slice(2);
for(const id of ids.length?ids:Object.keys(scores))render(id,scores[id]);
