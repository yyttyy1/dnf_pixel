# C1-03 哨塔外沿 · 隔离候选已通过（2026-12-25）

基线 `D:/dnf`，`master @ ffbfc53`。只写 `.agents/plans/m4/c1-room/`。主工程 `Config/`、源码、场景、现有导出、玩家档和 Git 未改。未做 Unity、画面可读性或人工平衡验收。

## 从工程根目录复验

```powershell
python -B .agents/plans/m4/c1-room/verify.py
```

需要 Python 3.10+、Node 和 pwsh 7。`--export-only` 仅校验导表，`--keep` 保留本目录 `run-*` 副本供审阅。默认复制实际 `Config/*.csv`、`Tools/export-config.mjs`、战斗、成长、世界及相关输入和旧测试，加入候选后校验并导出，再用 C# 加载生成的 `Assets/Data/CombatConfig.json`。开发档与临时目录都在副本内，退出清理。

## 表和接口

- `prepare.py` 只接受 `.agents/plans/m4/<分组>/<隔离副本>`；在副本安装 `ChapterRoom.csv`、`ChapterRoom.cs`、`ChapterGate.cs`，把 `rooms.mjs` 接入既有导表，在 `CombatConfig` 和 `BattleSimulation` 增加章节入口。`chapter-encounters/chapter1-encounters.csv` 和 `chapter1-route-rewards.csv` 原样作为两张输入表，不从奖励说明文字提取数值。网页和 Unity 同时导出 `chapterRooms`。
- 四个节点的敌人与地区来自遭遇表，实例与坐标来自 `ChapterRoom.csv`。`C1-01/02/04` 沿用 `trial_1/2/3` 的房间索引 `0/1/2` 与出生位置。`C1-03` 是新增独立节点，`Room=3` 只作内部区分，**不是第四个旧地下城楼层**。`RoomCount` 保持 3；章节不得由 `Room+1` 推算掉落、种子或下一层。
- 读 `ChapterGate.CanEnter(p, route, nodeId, out reason)`：实战前置取路线表之前的 `direct clear`，委托和补领条件取之前的 `RewardId`，复用 `WorldService.CanUseRoute`、互斥选择和 `openedRoutes`。第一房一律 `standard/mountain_trial`。标准线须实打 `C1-02` 并交坡地勘察才可进 `C1-03`；桥 `bridge/sentry_route`、钟 `clock/bell_gate` 修通并勘察后可跳过两房。三线皆需出发委托，最终对应同一 `C1-04 / old_tower / gatekeeper`。`C1-H1` 为房内事件，没有独立房间。
- `BattleSimulation.StartEncounter(nodeId)` 只负责单场。`EncounterId` 与 `RoomCleared.Detail` 为实际节点 ID；`RetryRoom()` 重新从配置生成同节点，清空残局；通关不自动跨房。`StartRoom()` 和 `ResetRun()` 返回旧三层语义。钟路线每战限响一次、救援、首通、回镇和存档都由会话层控制。结算组 `settlement/ChapterRoomAdapter.cs` 已按此接口适配；发给结算组的共享键是 `clear:C1-03 → c1_c03_clear`、`clear:C1-04 → c1_c04_boss`。

## 实测结果与边界

- 真实导表 `--check` 和完整导出通过，双端四房一致。重复实例、越界坐标、错误旧层映射、未知敌人、混编缺失、钟路错房、桥路错线、错误委托顺序共 8 例均拒绝，三份历史导出均未被覆盖。原 `CombatCoreTests`、`WorldM3Tests` 通过。
- `C1-03` 候选出生点巡山偶 `(620,500)`、抛石偶 `(780,560)`；真实 AI 的 `watcher_charge` 与 `thrower_stone` 有重叠预警。先按破势再停手，tick 1109 战败；重试 HP/MP、冷却、敌人、时钟复原，内存与磁盘长期进度不变。重新走位追击、普攻，1,228 tick 内有 354 tick 按住 X，剩余 126/150 HP。按相同命令序列重新开战，逐 tick 核对时间、阶段、坐标、生命、MP、动作和敌人状态一致。档种子 `20261224`，当前战斗出生点固定，AI 不取随机数。
- 标准、修桥、修钟、打完第二房再改修桥/钟，共五条路径：分别实打 4/2/2/3/3 房，均通关至 Lv.10，未打房间不生成实战标记。测试不直接改 `Enemies` 或伪造 `RoomCleared`；仅在测试代码把真实事件交给现有 `claim/ChapterClaims`，借用其 `M3TestAdapter` 与 `ClaimTests.Drops` 物品夹具。房间包本身没有结算入口或自定掉落，正式掉落仍待定。
- 结算组另报 `python -B .agents/plans/m4/settlement/verify.py` 已将此候选与 90 级、真实 `AdventureSession` 组合，三线各含有/无救援，共六条回放通过；该项由结算组执行。后续由主会话统一决定合入、面板及场景衔接。导表校验当前只约束首章；其余章节需扩充节点映射，不能直接套首章旧层索引和九步台账。

上下文：token 用量或压缩阈值不可读取，无法精确判断 90%。按独占目录约束，本文件兼作阶段交接，由主会话统一记录共享交接。
