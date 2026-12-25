// Candidate-only links between M4 chapter grants, progression and M3 definitions.
export function buildCampaign({loadTable, parseCost, splitList, fail, progression, items,
  recipes, equipmentSlots, dropTable, worldAreas, worldRoutes, enemies, skills}) {
  const check = (ok, message) => { if (!ok) fail(`M4: ${message}`); };
  function index(rows, key, label) {
    const map = new Map();
    for (const row of rows) {
      check(row[key] && !map.has(row[key]), `${label} 第 ${row.__line} 行 ${key} 为空或重复：${row[key]}`);
      map.set(row[key], row);
    }
    return map;
  }
  function uint(s, label, min = 1, max = 2147483647) {
    check(/^(0|[1-9]\d*)$/.test(s) && +s >= min && +s <= max, `${label} 越界：${s}`);
    return +s;
  }
  const table = (name, keys) => loadTable(`${name}.csv`, keys.split(' '));
  const plan = (name, keys) => table('../Planning/' + name, keys);
  const item = index(items, 'id', 'Item');
  const recipe = index(recipes, 'id', 'Recipe');
  const unlocks = new Map();
  for (const level of progression) for (const key of level.unlocks) {
    check(!unlocks.has(key), `重复解锁 ${key}`);
    unlocks.set(key, level.level);
  }
  const ledger = index(plan('ExperienceLedger', 'RewardId Trigger Kind XP Required RepeatPolicy Notes'), 'RewardId', 'XP');
  const clears = table('FirstClear', 'NodeId RewardId Grants Blueprints OptionalPool');
  const flags = new Map();
  const clearByNode = index(clears, 'NodeId', 'FirstClear');
  index(clears, 'RewardId', 'FirstClear');
  const firstClears = clears.map(r => {
    const {NodeId: nodeId, RewardId: rewardId} = r;
    check(ledger.get(rewardId)?.Trigger === 'clear:' + nodeId, `首胜与台账不符 ${nodeId}/${rewardId}`);
    const grants = parseCost(r.Grants, nodeId);
    check(grants.length, `空首胜包 ${nodeId}`);
    for (const {itemId, quantity} of grants) {
      check(item.has(itemId) && quantity <= 2147483647, `首胜物品无效 ${nodeId}/${itemId}`);
    }
    const optionalPool = r.OptionalPool ? uint(r.OptionalPool, nodeId) : 0;
    if (optionalPool) {
      const pool = dropTable.filter(d => d.room === optionalPool && !d.guarantee);
      check(pool.length && pool.every(d => d.firstClearOnly && d.entryKind === 'item'), `${nodeId} 未知或不合规抽选池`);
    }
    const blueprints = splitList(r.Blueprints);
    for (const key of blueprints) {
      check(!unlocks.has(key) && !flags.has(key), `${key} 等级或图纸重复发放`);
      flags.set(key, nodeId);
    }
    return {nodeId, rewardId, grants, blueprints, optionalPool};
  });
  const ascents = table('Ascension', 'Id Item FromRank ToRank Name RequiredLevel MaterialCosts UnlockFlag AttackDelta');
  index(ascents, 'Id', 'Ascension');
  const ranks = new Set();
  const ascensions = ascents.map(r => {
    const id = r.Id, fromRank = uint(r.FromRank, id, 0), toRank = uint(r.ToRank, id);
    const materialCosts = parseCost(r.MaterialCosts, id);
    check(item.get(r.Item)?.kind === 'equipment' && r.Name && toRank === fromRank + 1 && !ranks.has(`${r.Item}:${toRank}`), `升阶错误 ${id}`);
    ranks.add(`${r.Item}:${toRank}`);
    check(materialCosts.length && materialCosts.every(c => item.get(c.itemId)?.kind === 'material' && c.quantity <= 2147483647), `升阶材料无效 ${id}`);
    check(r.UnlockFlag === `ascend.${id}` && flags.has(r.UnlockFlag), `升阶图纸无效 ${id}`);
    return {id, item: r.Item, fromRank, toRank, name: r.Name, materialCosts,
      requiredLevel: uint(r.RequiredLevel, id, 1, progression.length), unlockFlag: r.UnlockFlag, attackDelta: uint(r.AttackDelta, id)};
  });
  for (const a of ascensions) check(!a.fromRank || ranks.has(`${a.item}:${a.fromRank}`), `前置升阶缺失 ${a.id}`);
  for (const r of recipes) {
    check(item.get(r.outputItem)?.recipeId === r.id, `物品配方反向引用不符 ${r.id}`);
    if (r.unlockFlag) check(r.unlockFlag === `recipe.${r.id}` && (unlocks.has(r.unlockFlag) || flags.has(r.unlockFlag)), `配方解锁无来源或错配 ${r.id}`);
    else check(['gatebreaker_edge', 'reckless_boots'].includes(r.id), `缺少图纸 ${r.id}`);
  }
  for (const key of flags.keys()) check(recipes.some(r => r.unlockFlag === key) || ascensions.some(a => a.unlockFlag === key), `图纸无对应内容 ${key}`);
  for (const key of unlocks.keys()) if (key.startsWith('recipe.')) check(recipe.get(key.slice(7))?.unlockFlag === key, `配方与等级标志不符 ${key}`);
  function exactRecipe(id, output, material, count, slot, level, unlockFlag) {
    const r = recipe.get(id), target = item.get(output);
    check(r?.outputItem === output && r.unlockFlag === unlockFlag && !r.repeatable && r.goldCost === 0 &&
      target?.slot === slot && target.requiredLevel === level && r.materialCosts.length === 1 &&
      r.materialCosts[0].itemId === material && r.materialCosts[0].quantity === count, `${id} 产物/等级/成本或开关不符`);
  }
  exactRecipe('forge_steel', 'rail_shoulders', 'rail_copper', 3, 'shoulder', 30, 'recipe.forge_steel');
  exactRecipe('gatebreaker_edge', 'gatebreaker_edge', 'gate_shard', 1, 'weapon', 6, '');
  check(unlocks.get('recipe.forge_steel') === 30, 'recipe.forge_steel 只在 Lv30 解锁');
  check(firstClears.find(r => r.nodeId === 'C1-04')?.grants.some(g => g.itemId === 'gate_shard' && g.quantity === 1), '断门锋需要 C1-04 实际首胜残片');
  const slotById = index(equipmentSlots, 'slot', 'Slot');
  for (const it of items) if (it.kind === 'equipment') check(slotById.get(it.slot)?.level <= it.requiredLevel, `装备早于槽位 ${it.id}`);
  for (const [skill, level] of Object.entries({swordsman_basic_attack:1, swordsman_chase:1, swordsman_break:1, swordsman_guard:1,
    swordsman_whirlwind:20, swordsman_parry:40, swordsman_skyfall:60, swordsman_edge_storm:80})) {
    check(skills[skill] && unlocks.get(`skill.${skill}`) === level, `技能解锁等级错误 ${skill}`);
  }
  const plans = index(plan('SkillPlan', 'SkillId Level NoHiddenRewardId CompanionUnlock PreferredEmptySlot Gate WindowMs BufferMs DurationMs HitAtMs DamageSum HitstopSumMs'), 'SkillId', 'SkillPlan');
  const review = index(plan('UnlockReview', 'Level Unlock Action'), 'Unlock', 'UnlockReview');
  check(plans.size === 4, '缺少四技计划');
  for (const p of plans.values()) {
    const term = review.get(p.CompanionUnlock);
    check(term?.Action === 'pending_feature' && term.Level === p.Level && !unlocks.has(p.CompanionUnlock), `待审标记不符 ${p.CompanionUnlock}`);
    check(ledger.get(p.NoHiddenRewardId)?.Required === '1' && unlocks.get(`skill.${p.SkillId}`) === +p.Level, `技能参考键/等级错误 ${p.SkillId}`);
  }
  const required = [...ledger.values()].filter(r => r.Required === '1');
  const total = progression.reduce((n, r) => n + r.expToNext, 0);
  check(required.reduce((n, r) => n + (+r.XP), 0) === total, '四章必经经验与成长表不符');
  index([...ledger.values()], 'Trigger', 'XP');
  for (const r of ledger.values()) {
    uint(r.XP, r.RewardId);
    const [kind, target] = r.Trigger.split(':');
    check(target && r.RepeatPolicy === 'once' && r.Kind === ({clear:'encounter', claim:'story', resolve:'hidden'})[kind] &&
      r.Required === (kind === 'resolve' ? '0' : '1'), `奖励类型/领取策略不符 ${r.RewardId}`);
    if (kind === 'clear') check(clearByNode.get(target)?.RewardId === r.RewardId, `缺少对应首胜包 ${target}`);
  }
  const c1 = index(plan('EncounterC1', 'NodeId LevelBand AreaId EncounterKind Enemies TeachingPurpose Warnings PlayerSolutions FailureRetry RewardSource VisibleReturn'), 'NodeId', 'EncounterC1');
  const routes = plan('RouteC1', 'Route WorldRouteId Step Trigger RewardId GrantMode');
  check(routes.length === 27 && c1.size === 5, '首章路线或遭遇不全');
  for (const [id, r] of c1) {
    check(worldAreas.some(a => a.id === r.AreaId) && splitList(r.Enemies).every(e => Object.hasOwn(enemies, e)), `${id} 首章地区或敌人无定义`);
  }
  const mainC1 = required.filter(r => r.RewardId.startsWith('c1_'));
  for (const name of ['standard', 'bridge', 'clock']) {
    const branch = index(routes.filter(r => r.Route === name), 'Step', name);
    check(branch.size === 9 && mainC1.length === 9, `首章路线不全 ${name}`);
    for (let step = 1; step <= 9; step++) {
      const r = branch.get(String(step));
      const fallback = name !== 'standard' && step >= 3 && step <= 6;
      check(r && worldRoutes.some(w => w.id === r.WorldRouteId && (w.requiredChoice || 'standard') === name), `首章路线引用错误 ${name}/${step}`);
      check(r.RewardId === mainC1[step-1].RewardId && r.Trigger === (fallback ? 'claim:route_survey' : ledger.get(r.RewardId).Trigger) &&
        r.GrantMode === (fallback ? 'backfill' : 'direct'), `补领策略错误 ${name}/${step}`);
    }
  }
  const regions = index(plan('Region', 'Chapter AreaId Name Palette EntryId EntryLevel ExitLevel HiddenXP Teaching'), 'AreaId', 'Region');
  const nodes = index(plan('Node', 'NodeId AreaId Name EncounterKind RequiredLevel Next Side RewardIds Enemies TeachingPurpose Warnings PlayerSolutions VisibleReturn'), 'NodeId', 'Node');
  const foes = index(plan('EnemyPlan', 'Id AreaId Name Role MaxHp MainTellMs OpenMs Counterplay'), 'Id', 'EnemyPlan');
  const referenced = new Set();
  check(regions.size === 3 && nodes.size === 21 && foes.size === 9 && ledger.size === 40 && clearByNode.size === 16, '章节覆盖不足');
  for (const [id, region] of regions) check(nodes.get(region.EntryId)?.AreaId === id && !worldAreas.some(a => a.id === id), `地区入口或重名 ${id}`);
  for (const [id, foe] of foes) {
    check(regions.has(foe.AreaId) && !Object.hasOwn(enemies, id), `敌人地区或重名 ${id}`);
    for (const key of ['MaxHp', 'MainTellMs', 'OpenMs']) uint(foe[key], id);
  }
  for (const [id, r] of nodes) {
    check(regions.get(r.AreaId)?.Chapter === id.slice(0, 2), `${id} 地区无定义`);
    uint(r.RequiredLevel, id, 1, progression.length);
    for (const next of [...splitList(r.Next), ...splitList(r.Side)]) check(nodes.has(next) || (id === 'C4-04' && next === 'ENDGAME_TRIAL'), `${id} 无效出口 ${next}`);
    for (const foe of splitList(r.Enemies)) check(foes.get(foe)?.AreaId === r.AreaId, `${id} 敌人不符 ${foe}`);
    const rewards = splitList(r.RewardIds);
    check(rewards.length && (!r.Enemies || clearByNode.get(id)?.RewardId === rewards[0]), `${id} 首胜引用缺失`);
    for (const key of rewards) {
      check(ledger.has(key) && key.startsWith(id.slice(0,2).toLowerCase() + '_'), `${id} 无效奖励 ${key}`);
      referenced.add(key);
    }
  }
  for (const key of ledger.keys()) if (!key.startsWith('c1_')) check(referenced.has(key), `无节点引用 ${key}`);
  return {firstClears, ascensions};
}
