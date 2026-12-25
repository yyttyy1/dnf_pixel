import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = file => fs.readFileSync(new URL(file, import.meta.url),'utf8');
const context = vm.createContext({});
for(const file of ['options.js','replay.js']) vm.runInContext(source(file), context);
new vm.Script(source('index.html').split('<script>')[1].split('</script>')[0]);
const {options, inspect} = vm.runInContext('({options,inspect})',context);
assert.equal(options.length,7);
for(const s of options){
  const id=s.rule.skillId;
  assert.equal(JSON.stringify(s.rule), JSON.stringify(JSON.parse(source(`rules/${id}.json`))));
  assert.equal(inspect(s,s.duration,{depth:42}).contacts,0,id);
  assert.equal(inspect(s,s.duration,{target:280}).contacts,0,id);
  assert.equal(inspect(s,s.duration,{cut:0}).contacts,0,id);
  assert.equal(inspect(s,s.duration).status,'结束');
  assert.ok(inspect(s,s.duration).contacts>0,id);
  const first=inspect(s,s.duration).events[0].at;
  assert.equal(inspect(s,first-.01).events.length,0);
  assert.ok(inspect(s,first).events.length>0);
  for(let frame=0;frame<=s.duration;frame+=1000/120){
    const actor=inspect(s,frame,{limit:38}).actor;
    assert.ok(actor.x>=0 && actor.x<=38 && actor.y>=0);
  }
}
const skill=name=>options.find(o=>o.rule.skillId==='swordsman_'+name);
const dance=skill('phantom_sword_dance'), draw=skill('air_break_draw');
assert.equal(inspect(dance,1260).contacts,6);
assert.equal(inspect(dance,1260,{cut:361}).contacts,2);
assert.equal(inspect(draw,828).contacts,0);
assert.equal(inspect(draw,829).contacts,1);
assert.equal(inspect(draw,1200,{target:88}).contacts,1);
assert.equal(inspect(draw,1200,{target:268}).contacts,1);
assert.equal(inspect(draw,1200,{target:269}).contacts,0);
assert.equal(inspect(draw,1200,{target:210,cut:829}).contacts,0);
assert.equal(inspect(draw,1200,{target:210,cut:830}).contacts,1);
assert.equal(inspect(skill('instant_slash'),490,{limit:38}).actor.x,38);
assert.equal(inspect(skill('instant_slash'),490).actor.x,112);
console.log('PASS C: 7 profiles; 120 Hz samples, contact boundaries, miss, interruption, detached wave, wall clamp and JS syntax.');
