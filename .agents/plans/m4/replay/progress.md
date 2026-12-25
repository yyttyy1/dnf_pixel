# M4 §6.3 · 当前三层试炼的离线回放（2026-12-25）

隔离工具与示例已交。项目根目录用 PowerShell 7.4+ 执行；本机 7.7 已验证。默认输出 JSON，指定 `-WriteReport` 才覆盖本目录的 `report.json`。

```powershell
pwsh -NoProfile -File .agents/plans/m4/replay/Run-Replay.ps1 -SelfTest -WriteReport
```

`trials.json` 固定种子 20261225、31 段输入。每段 `ticks` 按 120 Hz，`x`、`y` 各取 -1 / 0 / 1，方向延续整段；`press` 只在首 tick 触发，允许 BasicAttack / Chase / Break / Guard / Jump。`-Tape <路径>` 换输入，`-CompareTape <路径>` 额外拿另一份输入对照本次基准；首次输出差异立即报错退出。`-SelfTest` 独立修改内存中的示例输入，断言第一层第 124 tick 首个 ActionStarted 的 Detail 从 Break 变为 Guard。

| 当前试炼 | 已启用预设 | 首通 tick | 事件数 | 结果 |
|---|---|---:|---:|---|
| 1 巡山偶 | build_a · 旧制短剑 | 454 | 15 | Lv.1 → 2 |
| 2 双抛石偶 | build_a · 旧制短剑 | 842 | 23 | Lv.2 → 3 |
| 3 守门人 | build_b · 暮铁长剑 +1 | 934 | 32 | 进入二阶段一次，1037 tick 收到 Victory，Lv.3 → 4 |

`Trials.cs` 只用内存新档，种子通过 `ProgressionService` 影响实际掉落与强化；敌人 AI 开启，战斗本身没有随机接口。逐层正常进出，前两层材料按正式配方制作、强化、装备。`Replay.cs` 对照独立新档复跑、每房首次命中后重试再跑，两次各 2333 tick、70 事件，与基准一致。按房内 tick、队列顺序和事件所有字段比较，另验进房状态、结果、奖励和档案摘要；累计 `ElapsedMs` 依设计不归零，不计入逐次重试。仅内存持有轨迹，不存视频。

发现独立缺口：正常逐 tick 排空事件后重试清场通过；故意不读首个普攻事件就 `AdventureSession.RetryRoom()`，外层队列残留 ActionStarted、Swing（见 `pendingEventProbe`）。建议主线接入时清外层队列并加回归。本包未改共享代码或玩家档。

M4 主线、团本三构筑均 **0/3**。待十二槽/房间/团本落地后替换 `IReplayRoute` 的入口、装备解析和验收，再录各自输入。未将装备草案映射成当前四槽。token 用量或压缩阈值不可读取，无法精确判断 90%。

## 重试旧事件候选 · 2026-12-25

`retry-fix/retry-events.patch` 仅在 `AdventureSession.RetryRoom()` 旧试炼/世界路径成功重置后、`GateReached = false;` 下增加 `combatEvents.Clear();`。已与 settlement 组确认：章节分支自带清队列并提前返回，保留其拒绝条件和清理；本差分只套旧路径，不能移至方法入口。两组补丁未做整套联合编译。

复验 `python -B .agents/plans/m4/replay/retry-fix/verify.py`。独立编译原源码和候选副本通过：首 tick 普攻后立即成功重试，残留从 2 条变 0 条，再普攻能读到新 2 条；离场后重试失败保留 2 条；Completed 后重试失败保留全部 32 条，与未重试对照逐条同序、末尾 Victory。复用 `trials.json` 的三层、重放、每层重试，前后轨迹摘要相同（B0A138F7…72CF3681）。`report.json` 仍是正式工程原始基准；未修改正式文件或玩家档。
