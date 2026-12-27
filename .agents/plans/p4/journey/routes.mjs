// Build the acceptance workload; this does not run combat or mark any route cleared.
import {readFileSync} from 'node:fs';
import {strict as assert} from 'node:assert';

const paths = ['standard','bridge','clock'];
const builds = ['chase','guard','flow'];
const branches = ['AAA','AAB','ABA','ABB','BAA','BAB','BBA','BBB'];
const bosses = ['gatekeeper','mine_overseer','rift_lockmaster','court_keeper'];
const cores = ['gate_shard','rail_core','tide_core','dial_core'];
const [config, table, results] = process.argv.slice(2);
if (!!config !== !!table) throw new Error('Supply both campaign JSON and CampaignTables.cs or neither.');
if (config) {
  const read = file => readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  const data = JSON.parse(read(config));
  const source = read(table);
  const rooms = data.chapterRooms;
  assert.equal(rooms.length,16,'revisit matrix for changed campaign length');
  const enemyIds = new Set(data.enemies.map(e=>e.id));
  const used = new Set();
  for(let i=0;i<4;i++) {
    const chapter = `C${i+1}`;
    for(let j=1;j<=4;j++) {
      const id = `${chapter}-0${j}`;
      const spawns = rooms.find(r=>r.nodeId===id)?.spawns;
      assert(spawns?.length, `empty ${id}`);
      for (const s of spawns) {
        assert(enemyIds.has(s.enemyId),`${id}: unknown ${s.enemyId}`);
        used.add(s.enemyId);
      }
      if (j===4) {
        assert(spawns.some(s=>s.enemyId===bosses[i]),`missing ${bosses[i]} in ${id}`);
        const reward = data.firstClears.find(c=>c.nodeId===id);
        assert(reward?.grants.some(g=>g.itemId===cores[i] && g.quantity>0),`missing ${cores[i]}`);
        assert(source.includes(`RewardId = "${reward.rewardId}"`),`missing ledger entry: ${id}`);
      }
    }
    if (i>0) for (const fork of ['A','B'])
      assert(source.includes(`NodeId = "${chapter}-${fork}"`),`missing ${chapter}-${fork}`);
  }
  assert.equal(used.size,12,'revisit enemy coverage');
  for (const name of paths) {
    const rows = source.split(/\r?\n/).filter(line=>line.includes(`Route = "${name}"`));
    assert.equal(rows.length,9,`${name}: route steps`);
    assert.equal(rows.filter(line=>line.includes('GrantMode = "backfill"')).length,
      name==='standard'?0:4,`${name}: skipped rewards`);
  }
  assert(source.includes('Node = "ENDGAME_TRIAL", RequiredLevel = 90'), 'revisit trial gate');
  console.error('Static route assumptions match; gameplay not executed.');
}
const rows = ['caseId,c1,c2,c3,c4,build,firstPassCombatRooms,backfillRows,expectedLevel,expectedEnd,status,buildId,seed,evidence'];
for(const route of paths) for(const forks of branches) for(const build of builds){
  const standard = route==='standard';
  rows.push([`${route}-${forks}-${build}`,route,...forks,build,standard?16:14,
    standard?0:4,90,'ENDGAME_TRIAL','PENDING','','',''].join(','));
}
if (!results) {
  process.stdout.write(rows.join('\n')+'\n');
} else {
  // Read routeqa's plain scalar CSV only; don't overwrite the blank template or certify a build.
  const records = readFileSync(results,'utf8').replace(/^\uFEFF/,'').trim().split(/\r?\n/);
  const parse = line => line.split(',').map(value=>value.trim().replace(/^"|"$/g,''));
  const columns = parse(records.shift());
  const expected = new Map(rows.slice(1).map(row=>{
    const [id,,,,,,rooms] = row.split(',');
    return [id, Number(rooms)];
  }));
  const seeds = new Set();
  for(const record of records) {
    const values = parse(record);
    assert.equal(values.length,columns.length,record);
    const r = Object.fromEntries(columns.map((key,i)=>[key,values[i]]));
    const id = `${r.way}-${r.forks}-${r.template}`;
    assert(expected.has(id),`duplicate or undeclared case: ${id}`);
    assert.equal(r.preset,['build_a','build_b','build_c'][builds.indexOf(r.template)],id);
    assert.equal(r.state,'PASS',id);
    assert.equal(Number(r.rooms),expected.get(id),id);
    assert.equal(Number(r.grants),36,id);
    assert(/^\d+$/.test(r.seed),id);
    for (const key of ['c2Ticks','c3Ticks','c4Ticks','trialTicks'])
      assert(Number.isInteger(+r[key]) && +r[key]>0,`${id}: ${key}`);
    expected.delete(id);
    seeds.add(r.seed);
  }
  assert.equal(expected.size,0,`missing cases: ${[...expected.keys()].join(' ')}`);
  console.log(`${records.length} routeqa records match the matrix. Seeds: ${[...seeds].join(', ')}. Evidence check only.`);
}
