# M4 / 回声铜矿单房候选（隔离验证，2026-12-25）

`D:/dnf/.agents/plans/m4/combat-c2/`。按版本详细计划 §6、`../regions/{nodes,enemies}.csv`，沿用 `../c1-room` 的单房候选。**4 个战斗节点、5 份输入均完成**。只读共享工程，无正式导表、Unity 接入、美术、结算、存档写入或自动战斗。主会话统一接入。

从工程根执行 `python -B .agents/plans/m4/combat-c2/verify.py`（Python 3.10+、Node、pwsh 7.1+）。复制当前源表、导表器、战斗及世界类型到本目录独占 `.run-*`；只在该副本安装 `c1-room/prepare.py`，导入三敌三招。`bind` 按节点键拼四房，校验组成、实例、坐标、主招血量时长和冲锋距离，取 `../progression/CharacterProgression.draft.csv` 基础属性。`Run-Mine.ps1` 编译副本+模块+测试，退出清理临时副本。`MINE_TRACE=1` 可看按键段末状态。

|房间|裸装等级 / 攻击倍率|剩余 HP|模拟毫秒（含胜利过渡）|实际死亡顺序|
|---|---:|---:|---:|---|
|C2-01|10 / 3.0|102/240|12700|轨盾卫|
|C2-02|15 / 3.6|98/275|17642|运石手 → 轨盾卫|
|C2-03 / A|23 / 4.5|112/335|17441|运石手 → 盾 2 → 盾 1|
|C2-03 / B|23 / 4.5|151/335|17441|运石手 → 盾 1 → 盾 2|
|C2-04 失败后同实例重试|30 / 5.2|63/390|23700|运石手 → 铜轨督工|

`tapes.txt` 只由测试执行，无决策和随机数：每段数值为 120Hz tick 数，R/L/U/D 是右左上下（D 在此文本仅表示下），X 每 60 tick 短按一次，S/A 首 tick 按一次，`_` 等待。完整回放使用真实出生点和 `CombatCommand`，攻击倍率按基础攻击 / 1 级基础攻击，HP/MP 直接读成长草案；无物品、强化、隐藏、稀有掉落或新技能。各房独立构造同级裸装属性，不代表全档成长或玩家用时。

`MineTests.cs` 另有机制对照：三招各自预警无伤、生效一次、恢复按表；正面 X 被格挡不激活 A，越过盾背 X 能命中，S 拆盾；离开锁点躲开落石，异轨引离、预警 S、落锤前自然断链；精英全程双盾不同时亮线或冲锋，重试保留上下出生位。首领反例先杀运石手、打到二阶段后停手致败，无清房/胜利，重试复原敌人、连线、HP/MP、计时、相关冷却、动作和事件队列；胜利只发一次清房和一次 Victory。为隔离单条机制，时序测试延迟同场其他敌人的决策，背击与连线拦截各调整一只敌人的起始 X；五条完整回放不改敌人状态。

## 接入契约与待验

- `Enemy.delta.csv`、`EnemyAttack.delta.csv` 同正式表头，可由主会话合入导表副本；`ChapterRoom.delta.csv` 同 C1 六列，敌人顺序来自地区 `Enemies`。`verify.py` 的 JSON 拼接只供本包测试，不替代正式章节加载器。`roomIndex` 仅本地连续编号，跨章用 `nodeId`，不写旧三层 DungeonRoom。
- `MineEncounter.cs` 用 `BattleSimulation` partial，所需 4 处适配逐行见 `verify.py:setup`：生成房间敌人后 `BeginMineRoom()`；命中空间检查后 `MineBlocked(enemy)`；AI 开关后 `TryUpdateMine(enemy, deltaMs)`；矿区被 S 打断时硬直取各招 `recoveryMs`。沿用原 EnemyBrain 的生效、恢复、受击和半血转阶段。正常入口先校验世界选择，再调用 `StartMineEncounter(nodeId, selectedFork)`；C2-03 强制 `C2-A/C2-B`，其他房可省。勿直接调用通用 `StartEncounter` 绕过分路。重试走 `RetryRoom`，以 `RoomCleared.Detail` 和该实例最终状态核对成功。
- 表现层读取 `MineShieldRaised`、`MineLinkActive`、`EnemyWarning`、`WarningProgress`；`Blocked.Detail=mine.link/mine.guard` 是敌方阻挡。督工与运石手 X 差 ≤260 且 Y 差 ≤34，并且接近中或预警前 2/3 才连线。督工入场等待 500ms，运石手 540ms。预警锁定 `TargetX/Y` 为冲锋终点或砸击中心；轨道半宽 `rangeDepth/2+12`，横扫端点各加敌人 Radius。圈沿用 ResolveArea 椭圆，半径 `rangeX/2+12`、`rangeDepth/2+10`。黄红变色、盾面和连线可读性尚未做 Unity 验收。
- 未验证世界门槛、真实装备组合与 15–25% 档差、XP 掉落、整章串联、三构筑全主线、真人手感和联机。记录仅限该目录；token 用量或压缩阈值不可读取，无法精确判断 90%。
