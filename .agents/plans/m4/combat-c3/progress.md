# 逆潮裂谷 C3 遭遇候选 · 2026-12-25（上海）

`D:/dnf`，`master` 基线 `ffbfc53`。只写 `.agents/plans/m4/combat-c3/`，未改正式工程、共享加载器、其他候选包或 Git 历史。状态为独立规则已验证，等待主会话汇合。

在根目录执行 `python -B .agents/plans/m4/combat-c3/check.py`（Python 3.10+、Git、Node、PowerShell 7.1+）。`verification.txt` 为实跑输出，里面的导出路径相对于脚本自建的 `run-*` 临时副本。脚本读 `../level-cap`、`../skill-drafts`、`../skill-unlock`、`../skill-runtime`、`../c1-room` 的候选，在副本内叠加、导表、校验 `../regions` 预算并编译 C#；结束自动清理。`RiftChecks.cs` 只送预定的 120 Hz `CombatCommand` 输入，无 AI 控制玩家、改敌人状态、跳胜或奖励结算。

## 实测

|场景|对照结果|
|---|---|
|潮尺滩 C3-01|100/100 测试体原地吃 1350 ms 环后 HP/MP 65/64，提前 S 为 100/75，离圈 100/100。19 蓝被抽至 0，实际扣 19；X 回至 8，A 不取消 X，S 不启动。|
|回流堤 C3-02|青闪锁轴 800 ms 后突槌；正面 D、背面 D、侧移分别剩 HP 100、18、100；正挡完站住仍会吃后续缩环，余 65/64。|
|潮眼 C3-03|近小环、远大环依次预警。Y=437.7 / 562.3，东闸余蓝 279 / 243，西闸 243 / 279。干岸只免汲能环，槌仍要躲或挡。|
|逆潮闸心 C3-04|370 ms 青闪骗招，S 破甲失败退 25 蓝并清冷却；1460 ms 压场环 S 成功打断余 633/280。额外极值用 81.25 倍攻击恰好打至半血，阶段切换一次、硬直仍有 1800 ms。湿岸 D 挡不住回流，余 517/235；对应干岸余 633/305。两路上下岸互换均实测。|
|重试 / 门槛|错误分支、缺分支均拒绝且不改变当前战况；施放中与战败后重试都回到短青闪首招，清输入、事件、CD、资源与伤势，保留原分支，转 C1 不泄漏。四种入场 XP 36869/36949/38319/38399 的成长快照都拒装天落、直发指令无效；另建 Lv60（38906 XP）对照可施放扣 46。C3-H1 须在 C3-04 后开放，首次胜利 +5900 后最低 42769。|
|首领固定回放|`GateReplay()` 用 36869 XP 新角色的 `CreateBuild()`（Lv58）横移、正挡、长环 S、两段 X 及追步。第 73 tick 挡、第 161 tick 破势；未装额外技能。20,483 ms 后 HP 305、MP 291、首领 0，阶段二、`RoomCleared.Detail=C3-04`、`Victory` 各一次。另有全程站桩失败对照。|

## 接入顺序

1. `Enemy.delta.csv`、`EnemyAttack.delta.csv` 是同表头增量，`Kind` 白名单增加 `area_lock`、`charge`；3 敌 5 招。`ChapterRoom.delta.csv` 沿用 C1 六列，敌人 ID 依 `regions/nodes.csv` 顺序配对；`RiftRule.csv` 按 `(NodeId,InstanceId)` 关联招式、首次延迟、扣蓝量。`check.py:merge` 临时往导出对象追加四个房间和七条规则。正式汇合要在现有统一导表入口并入这些校验和 `CombatConfig.riftRules`；本样机不构建 C3 世界入口或分配永久房间编号。
2. `RiftBattle.cs` 是 `BattleSimulation` 的独立 partial。`StartEncounter(nodeId, branchId = null)` 提交前调用 `BindRiftBranch`，C3-03/04 要完整 `C3-A`（脚底 Y ≤ 458，东闸）或 `C3-B`（Y ≥ 548，西闸），重试每次生成敌人后 `InitializeRift()`。外层须取已提交的分支，负责前置条件和隐藏解锁；禁止把 M3 敲铃用于 C3。
3. `UpdateEnemies` 在 AI 开启后、原 `EnemyBrain.Update` 前以 `TryUpdateRift` 分流。预警锚点是桩/首领脚下，水环为 `rangeX/2, rangeDepth/2` 椭圆，裁去干岸；收缩是时间提示，伤害区固定。下游订阅 `EnemyWarning` 和追加在枚举末尾的 `MpDrained`（`Damage` 为实际扣蓝值）。槌沿锁轴，干岸不挡槌或短青闪；扣蓝环不可正挡，按次结算并下限 0。
4. `ResolvePlayerHit` 要在 `DamageEnemy` **前**捕获 `RiftOpenMs`，避免半血阶段先抹掉当前招式；共用战斗核心两处追斩输入分支都加 `Mp >= 20`，避免零蓝仍能追斩。具体替换锚点见 `check.py:prepare`。这些共享修改由汇合组统一接，不要覆盖其他章节或技能运行时。

未验：前 3 房只跑机制对照，未回放完整四房路线、三套装备或真人平衡；未做 HUD、动作、美术、存档、世界、结算和 Unity。首通前天落门槛依赖当前合法经验路径和技能解锁快照；异常高等级档的世界准入由外层负责。token 用量或压缩阈值不可读取，无法精确判断 90%；由主会话统一交接。
