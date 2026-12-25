// Consume the already validated graph and enemy plan. No post-export JSON mutation.
export function addRegions(loadTable, toInt, fail, rooms, nodes, foes, enemies, attacks) {
  const table = (name, headers) => loadTable(name + '.csv', headers.split(' '));
  const check = (ok, id, reason) => { if (!ok) fail(`${id}: ${reason}`); };
  const rules = new Map();
  for (const r of table('RiftRule', 'NodeId InstanceId MainAttackId OpeningMs DrainMp')) {
    const key = `${r.NodeId}/${r.InstanceId}`;
    const openingMs = toInt(r.OpeningMs, key), drainMp = toInt(r.DrainMp, key);
    check(!rules.has(key) && openingMs >= 0 && drainMp >= 0, key, 'duplicate or invalid rift rule');
    rules.set(key, {nodeId:r.NodeId, instanceId:r.InstanceId, mainAttackId:r.MainAttackId, openingMs, drainMp});
  }
  const riftRules = [];
  const targets = new Map([...nodes].filter(([, node]) => node.Enemies));
  const layouts = table('RegionalRoom', 'NodeId Name LegacyDungeonId InstanceIds SpawnX SpawnY');
  layouts.sort((a, b) => a.NodeId.localeCompare(b.NodeId));
  for (const row of layouts) {
    const nodeId = row.NodeId, node = targets.get(nodeId);
    check(node && node.Name === row.Name && !row.LegacyDungeonId, nodeId, 'invalid or duplicate regional room');
    targets.delete(nodeId);
    const [ids, instances, xs, ys] = [node.Enemies, row.InstanceIds, row.SpawnX, row.SpawnY].map(s => s.split('|'));
    check([instances, xs, ys].every(a => a.length === ids.length) && new Set(instances).size === ids.length,
          nodeId, 'spawn count or duplicate instance');
    // The court staggers the second mirror; the mine holds one rear and one foreman reference.
    if (nodeId === 'C4-03') check(node.Enemies === 'court_mirror|court_scribe|court_mirror', nodeId, 'mirror order');
    if (node.AreaId === 'echo_mine') check(['mine_slinger', 'mine_overseer'].every(foe =>
          ids.filter(id => id === foe).length <= 1), nodeId, 'ambiguous mine escort');
    const spawns = ids.map((enemyId, i) => {
      const instanceId = instances[i], key = `${nodeId}/${instanceId}`, e = enemies[enemyId], plan = foes.get(enemyId);
      const x = toInt(xs[i], key), y = toInt(ys[i], key);
      check(instanceId && e && plan && plan.AreaId === node.AreaId && e.name === plan.Name && e.maxHp === +plan.MaxHp,
            key, 'enemy definition disagrees with regional budget');
      check(x >= 68 + e.radius && x <= 1126 - e.radius && y >= 424 + e.depthRadius && y <= 582 - e.depthRadius,
            key, 'spawn outside arena');
      let tell = attacks[e.attacks[0]], recovery = attacks[e.attacks.at(-1)];
      if (node.AreaId === 'rift_vale') {
        const rule = rules.get(key);
        check(rule && e.attacks.includes(rule.mainAttackId) && attacks[rule.mainAttackId].interruptible,
              key, 'missing or foreign rift attack');
        tell = recovery = attacks[rule.mainAttackId];
        rules.delete(key);
        riftRules.push(rule);
      }
      check(tell.warningMs === +plan.MainTellMs && recovery.recoveryMs === +plan.OpenMs, key, 'timing budget mismatch');
      return {enemyId, instanceId, x, y};
    });
    rooms.push({nodeId, name:row.Name, areaId:node.AreaId, legacyDungeonId:'', roomIndex:rooms.length, spawns, entrances:[]});
  }
  check(!targets.size && !rules.size && rooms.length === 16, 'RegionalRoom', 'missing room or orphan rule');
  check(enemies.court_keeper.attacks.join('|') === 'court_arc|court_drain|court_seal' &&
        ['court_script','court_seal'].every(id => attacks[id]?.shape === 'court_wall' &&
          attacks[id].rangeDepth === 56 && attacks[id].rangeX === 24), 'moon_court', 'invalid sequence or gate');
  check(attacks.mine_cart.shape === 'line' && attacks.mine_cart.speed * attacks.mine_cart.activeMs === 1000 * attacks.mine_cart.rangeX,
        'mine_cart', 'telegraph differs from actual sweep');
  return riftRules;
}
