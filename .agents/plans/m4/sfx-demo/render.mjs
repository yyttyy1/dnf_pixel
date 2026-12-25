import {createHash} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {cues,join,detail,trial} from './events.mjs';
import {examples,mix} from './mixes.mjs';
import {rate,wave,peak,db,synth} from './synth.mjs';

const here=path=>new URL(path,import.meta.url);
const bank=new Map(), manifest={format:'PCM16 mono',rate,join,detail,trial,
  joinPriorityDToB:['BreakFailed','RepairSuccess','RepairFailed','DeliverySuccess','DeliveryFailed','CraftSuccess','CraftFailed'],
  cues:[], examples:[]};
for(const dir of ['wav','mix']) mkdirSync(here(dir),{recursive:true});

function save(dir,{signal,...data}) {
  const pcm=wave(signal), file=`${dir}/${data.id}.wav`, n=signal.length;
  writeFileSync(here(file),pcm);
  const hash=createHash('sha256').update(pcm).digest('hex');
  const rms=Math.sqrt(signal.reduce((a,x)=>a+x*x,0)/n), top=peak(signal);
  return {...data,file,ms:Math.round(n*1000/rate),peakDb:+db(top).toFixed(2),rmsDb:+db(rms).toFixed(2),
    sha256:hash,shape:Array.from({length:64},(_,i)=>Math.round(100*peak(signal.subarray(i*n/64,(i+1)*n/64))/top))};
}
for(const {render,...data} of cues) {
  const signal=synth(data.id,data.ms,data.priority,render);
  bank.set(data.id,{...data,signal});
  manifest.cues.push(save('wav',{...data,signal}));
}
for(const sample of examples) manifest.examples.push(save('mix',mix(sample,bank)));
writeFileSync(here('bank.json'),JSON.stringify(manifest,null,2)+'\n');
const page=here('player.html.in');
writeFileSync(here('index.html'),readFileSync(page,'utf8').replace('__BANK_JSON__',()=>JSON.stringify(manifest).replaceAll('<','\\u003c')));
console.log('Rendered:',manifest.cues.length,'cues,',manifest.examples.length,'mixes');
for(const {id,peakDb,advantageDb} of manifest.examples) console.log(id,peakDb,'dBFS / warning margin:',advantageDb);
