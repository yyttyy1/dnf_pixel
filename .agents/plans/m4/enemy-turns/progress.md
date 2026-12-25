# 守门人自然选招与预警 · 隔离验证完成

2026-12-25 上海，D:\dnf，`master` 基线 `ffbfc53`。只写本包。正式工程未改，未提交。已通知战斗汇合组与 F3。

**结论**：修前未给 `AttackSequence` 加一，初始 0 使首领第一阶段只能普通冲撞、第二阶段只选撞墙冲锋；`Update` 收到 `onWarning` 却未调用。既有 `CombatCoreTests` 手设砸击、`WorldM3Tests` 手设预警，无法证明自然可达。修前后同一组默认角色、房间、AI 和手动指令已实际复现。新用例不设敌人位置、生命、阶段、轮次或招式。

- [可叠差分](enemy-turns.patch)（仅 `EnemyBrain.cs`，新增 3 行含注释）及[候选全文](edit/Assets/Scripts/Combat/EnemyBrain.cs)。预警完成锁定后记一次已选轮次；只在 `Approaching → Warning` 同 tick 调一次委托。选择用加一前的计数。打断、半血转段不退轮，重试新实例归零。保留现有选招、判定、阶段、时长和伤害，没有新增 API。
- 轮次余数 0/1/2：一阶段普通冲撞/近距砸击/普通冲撞，二阶段撞墙冲锋/普通冲撞/近距砸击。砸击要求横距 ≤150，远距回退沿用各阶段原判；纵深差 >58 不选。砸击**选择距离**与**实际命中椭圆**（半轴 87、47）不同。`EnemyWarning` 的 `SourceId` 是实例，`Detail` 是招名 ID，X/Y 是敌人脚点；抛石应读 `TargetX/Y`。`EnemyAttack` 代表生效起点，命中另看结算。
- 13:50 首次复现及差分检查通过；13:59 [验证脚本](verify.py) 完成。仓库根运行 `python .agents/plans/m4/enemy-turns/verify.py`，依赖 Git、pwsh 7.1+、Python。脚本在本包临时副本先测原版，再以 `git apply --whitespace=error` 叠差分、核对候选全文并测修后。原 `Run-CombatTests.ps1`（含输入）、`Run-ProgressionTests.ps1`、`Run-M3Tests.ps1` 均未修改，四套全部通过。脚本限制临时存储到本包。仅验证 C# 规则，未测 Unity 画面、音响或手感。

## 回放与复验

[修前](before.csv) / [修后](after.csv) 是 120 Hz、首 tick 为 1 的变化记录（输入、状态、事件变化及首末；逐敌人一行，重复输入沿用前值）。[EnemyTurnsTests.cs](EnemyTurnsTests.cs) 可与 Combat 同程序集调用 `EnemyTurnsTests.Run(config)` 仅验修后；`Replay(config, true)` 特用于复现旧缺陷。逐 tick 对照每个实例的状态边沿、预警字段、次数、锁向、落点与生效事件。七组修前预警事件 0，修后 23 次起手对应 23 次预警，五招均覆盖。

| 输入组 | 实测 |
|---|---|
| near | 380–399 向右，其余待机。213 首次冲撞预警；519 相距 51.27，修前再冲撞，修后砸击；582 生效，583 受伤 24。 |
| phases | 519 远距回退，601 破势中断；1150 新预警，1183 普攻打到 112/240 触发转段中断。修前二阶段连续三次撞墙冲锋；修后 1314 普通、1663 砸击、1923 撞墙预警，纵深躲开，2065 在 X=106 撞晕 1400 ms。 |
| cross / phase2far | 一阶段远距回退后绕背，已锁向左的冲锋不追踪；二阶段砸击槽横距 176.08 回退普通冲撞。 |
| armor | 521 破势，562 失败 `armored`，砸击正常结算，破势返还 MP 和冷却。 |
| watcher / throwers | 巡山偶锁冲锋轴、两只抛石偶独立锁落点；走位躲避后满血。 |

重试另测：二阶段预警且留有未读事件时执行 `BattleSimulation.RetryRoom`，队列清空，下一次 213 首招重新计 1。`AdventureSession` 已转发的 UI 事件由现有 M2/M3 界面重试代码另行清空。

[桥钟修前](before-bell.csv) / [修后](after-bell.csv) 通过 [BellTurnsTests.cs](BellTurnsTests.cs) 使用内存存储、实际首通授绳、维修及 `EnterWorldRoute`。钟路 519 砸击预警，520 敲铃中断（无砸击生效），750 第三轮普通冲撞；重试后 313 中断已在生效的普通冲撞，543 启动下一轮。两次均 1800 ms 硬直，无空敲消耗或重复使用。桥路相同窗口始终无铃；重试不改长期进度。

token 用量或压缩阈值不可读取，无法精确判断 90%；主会话按授权统一保存交接。
