# M4 四招战斗适配候选 · 2026-12-25（上海）

状态：D:/dnf `master`，基线 `ffbfc53`。已在本包私有副本编译、运行。交付 `skill-runtime.patch` 仅涉及 `Assets/Scripts/Combat/{CombatActor,BattleSimulation}.cs`；工程源码和正式表均未写入。未提交。主会话负责合并和项目交接。

## 复验

在工程根目录执行 `python .agents/plans/m4/skill-runtime/verify.py`。需要 Python、Git、Node 和 PowerShell 7.1+。脚本复用 `../skill-unlock/verify.py` 的 `prepare(tree)` 与 `apply_unlocks(tree)`，在本目录内新建副本，按 `level-cap` → `skill-drafts` 增量四表 → `skill-unlock` → `skill-runtime.patch` 顺序叠加。调用现有导表与 `run-tests.ps1`，正常或失败均清理自建副本；加 `--keep` 可留查。已有副本可单独调用本脚本 `apply_runtime(tree)`，tree 应为工程内独立副本绝对路径。无需 `edit/` 即可复验。

`CombatCoreTests`、`ProgressionM2Tests`、`WorldM3Tests`、`RuntimeTests` 已全通过。测试以 `ProgressionService` 新角色在内存获得 62,388 XP，使用 `CreateBuild()` 得到 Lv80 解锁快照，部分场景覆盖攻击、MP、冷却倍率以控制变量。使用真实 `BattleSimulation.Tick`、`SkillTimeline` 和敌人判定；场景会布置站位、预警和落石起始状态，非正式关卡或真人试玩。

|技能|120 Hz 全中 tick（起手为 1）|收招 tick|扣 MP|基础冷却 ms|基础各击|顿帧总 ms|
|---|---|---:|---:|---:|---|---:|
|旋风|26、51|83|32|6000|10、12|70|
|招架|13|42|12|5000|16|45|
|天落|53|102|46|10000|34|85|
|刃风|32、54、76|115|60|14000|11、13、16|95|

- 逐击验证攻击 ×1.25、冷却 ×0.75、施放中仅按有效时间减冷却。招架 100 ms 判定在第 13 tick：现有 `1000f/120f` 累加 12 次略小于 100，未改公共时钟。旋风前后双扫；天落近身盲区；纵深差 32 命中、33 落空；刃风三次判定之间可转身。新招不打断敌人预警。受击按表 `interruptible` 取消本次余段，保留扣蓝和冷却；四招起手受击、刃风首段命中后再受击已测。
- 正面精准挡置一次资格，完整回风守第 50 tick 结束，下一次指令为窗口起点。延迟 0、35 tick 可手动起手，36、37 已过期，即 `[0,300)` 有效毫秒；末段提前 1、10 tick 能缓存，11 已失效，不自动还击。普通挡、同次精准后普通挡、背击、暂停/设置清输入、跳跃、先用普攻或另一招、重试与重开均测试。保留旧破势增伤逻辑。
- 锁定/非法/重复/超槽快照拒绝，外部数组修改不影响战斗；空挥不返费，恰好够蓝可用，不够蓝不占冷却，冷却后可重放。普通换房保留资源和冷却，重试补满 HP/MP、清冷却、事件、动作、短按和招架资格。

## 主会话接入点

`new BattleSimulation(config, enableEnemyAi, build, equippedSkillIds)` 最后一参是可省略的 `string[]`，由装配组 `SkillLoadout.Snapshot(build)` 给出，F/G/H 顺序，空位 `null` 或空字符串。无快照不自动装备。按 `CombatBuild.HasUnlockedSkill(id)` 校验，不消费等级、角色档或键码。非法快照抛 `ArgumentException`，非法指令直接忽略。`new CombatCommand(..., equippedSkillId: id1, secondSkillId: id2, thirdSkillId: id3)` 只传当 tick 的按下沿，裸 ID；保留旧动作优先级，新增请求按入场顺序选首个合法。`SkillPlan.csv` 非导表输入，四招缓存 140/90/180/140 ms 与招架窗口 300 ms 在候选中显式定义；其余成本、判定和时长取现有四表。

`Action == CombatAction.EquippedSkill` 时用 `EquippedSkillId` 读当前技能，`GetSkillAvailability(id)`、`GetSkillCooldownMs(id)` 查询状态与冷却。`ActionStarted`、`Hit` 的 `Detail` 为裸 ID；受击取消发 `Interrupted`（来源敌人，目标 `player`，`Detail` 为被取消技能 ID）。未启用预留键，未接入实际整备入口、HUD、存档、正式帧或 Unity；与其他涉及同两文件的候选须由主会话协调合并后复验。

当前 token 用量或压缩阈值不可读取，无法精确判断 90%。本包记录仅写在授权目录内。
