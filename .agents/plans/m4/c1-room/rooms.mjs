// Installed alongside buildWorldRoutes in the private exporter by prepare.py.
function buildChapterRooms(enemies, dungeons, areas, routes) {
  const encounters = loadTable('ChapterEncounter.csv', [
    'NodeId', 'LevelBand', 'AreaId', 'EncounterKind', 'Enemies', 'TeachingPurpose', 'Warnings',
    'PlayerSolutions', 'FailureRetry', 'RewardSource', 'VisibleReturn',
  ]);
  const layouts = loadTable('ChapterRoom.csv', ['NodeId', 'Name', 'LegacyDungeonId', 'InstanceIds', 'SpawnX', 'SpawnY']);
  const steps = loadTable('ChapterRouteStep.csv', ['Route', 'WorldRouteId', 'Step', 'Trigger', 'RewardId', 'GrantMode']);
  const byId = new Map(encounters.map(row => [row.NodeId, row]));
  if (byId.size !== encounters.length || byId.get('C1-H1')?.EncounterKind !== 'hidden')
    fail('ChapterEncounter: duplicate node or missing embedded rescue');
  const rooms = new Map();
  const legacy = new Map([['C1-01', 'trial_1'], ['C1-02', 'trial_2'], ['C1-03', ''], ['C1-04', 'trial_3']]);
  for (const r of layouts) {
    const ctx = `ChapterRoom.csv:${r.__line} ${r.NodeId}`;
    const origin = byId.get(r.NodeId);
    if (!origin || !r.Name || rooms.has(r.NodeId) || origin.EncounterKind === 'hidden' ||
        legacy.get(r.NodeId) !== r.LegacyDungeonId || !areas.some(a => a.id === origin.AreaId))
      fail(`${ctx}: invalid room, legacy mapping or area`);
    const old = dungeons.find(d => d.id === r.LegacyDungeonId);
    if (r.LegacyDungeonId && !old) fail(`${ctx}: unknown legacy dungeon`);
    const [ids, instances, xs, ys] = [origin.Enemies, r.InstanceIds, r.SpawnX, r.SpawnY].map(v => v.split('|'));
    if ([instances, xs, ys].some(a => a.length !== ids.length) || new Set(instances).size !== ids.length)
      fail(`${ctx}: invalid spawn count or duplicate instance`);
    const spawns = ids.map((enemyId, i) => {
      const instanceId = instances[i];
      const enemy = enemies[enemyId];
      if (!Object.hasOwn(enemies, enemyId) || !instanceId) fail(`${ctx}: unknown enemy or empty instance`);
      const x = toInt(xs[i], ctx), y = toInt(ys[i], ctx);
      if (x < 68 + enemy.radius || x > 1126 - enemy.radius || y < 424 + enemy.depthRadius || y > 582 - enemy.depthRadius)
        fail(`${ctx}: spawn outside arena`);
      return { enemyId, instanceId, x, y };
    });
    if (r.NodeId === 'C1-03' && (origin.AreaId !== 'mountain_road' || origin.EncounterKind !== 'mixed' ||
        ids.map(id => enemies[id].kind).sort().join('|') !== 'thrower|watcher')) fail(`${ctx}: expected mixed room`);
    if (r.NodeId === 'C1-04' && (origin.EncounterKind !== 'boss' || origin.Enemies !== 'gatekeeper' ||
        origin.AreaId !== 'old_tower' || old.layer !== dungeons.length)) fail(`${ctx}: expected shared gatekeeper`);
    rooms.set(r.NodeId, { nodeId: r.NodeId, name: r.Name, areaId: origin.AreaId, legacyDungeonId: r.LegacyDungeonId,
      roomIndex: old ? old.layer - 1 : dungeons.length, spawns, entrances: [] });
  }
  if (rooms.size !== legacy.size || encounters.length !== rooms.size + 1) fail('ChapterRoom: missing first chapter room');

  // Same reward keys on all paths; only direct clear steps represent playable rooms.
  const lines = [['standard', 'standard'], ['bridge', 'boss_direct'], ['clock', 'boss_bell']];
  const plan = route => steps.filter(s => s.Route === route).sort((a, b) => a.Step - b.Step);
  const base = plan('standard');
  const required = ['clear:C1-01', 'claim:patrol_report', 'clear:C1-02', 'claim:slope_survey',
    'clear:C1-03', 'claim:tower_route', 'claim:tower_briefing', 'clear:C1-04', 'claim:chapter_close'];
  if (steps.length !== 27 || new Set(base.map(s => s.RewardId)).size !== 9 ||
      base.some((row, i) => row.Trigger !== required[i])) fail('ChapterRouteStep: incomplete or misordered chapter');
  for (const [route, mode] of lines) {
    const rows = plan(route);
    const path = routes.find(p => p.id === rows[0]?.WorldRouteId);
    if (!path || path.mode !== mode || rows.length !== 9 ||
        (route !== 'standard' && (path.requiredChoice !== route || path.layer !== dungeons.length)))
      fail(`ChapterRouteStep: invalid world route ${route}`);
    const priorClaims = [], priorClears = [];
    for (const [i, row] of rows.entries()) {
      const skip = route !== 'standard' && i >= 2 && i <= 5;
      if (row.Step !== String(i + 1) || row.WorldRouteId !== path.id || !row.RewardId || row.RewardId !== base[i].RewardId ||
          row.GrantMode !== (skip ? 'backfill' : 'direct') || row.Trigger !== (skip ? 'claim:route_survey' : base[i].Trigger))
        fail(`ChapterRouteStep: invalid path ${route} / ${row.Step}`);
      if (row.Trigger.startsWith('clear:')) {
        const room = rooms.get(row.Trigger.slice(6));
        if (!room) fail(`ChapterRouteStep: unknown room ${row.Trigger}`);
        // Patrol happens before anyone repairs a landmark: only mountain_trial starts C1-01.
        if (i !== 0 || route === 'standard') room.entrances.push({ route, worldRouteId: path.id,
          priorClaims: [...priorClaims], priorClears: [...priorClears] });
        priorClears.push(row.Trigger);
      }
      priorClaims.push(row.RewardId);
    }
  }
  return [...rooms.values()];
}
