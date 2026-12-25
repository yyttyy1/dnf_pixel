# M4 技能组合 · 隔离通过

2026-12-25（上海），D:\dnf，master `ffbfc53`。只写本目录。工程根目录复验（Python 3.9+、Git、Node、PowerShell 7.1+），实跑 exit 0：

```powershell
python -B .agents/plans/m4/skill-combined/verify.py
```

`inputs.sha256.json` 锁定 67 项原始输入，清单 SHA256 `0c76996a77f032e5066468da28848ba7da690996d59e407d051a6549da986be6`。漂移时默认停止并列出路径；审过变更才能用 `--lock` 在通过后更新。临时工程及测试档在本目录内创建、自动清理。导出 90 级、8 招，数据桥 `CombatConfig.json` 逐字节一致，`CharacterProgression.csv` 未被覆盖，实测保留 Lv20 腰带和 Lv80 耳环。

**合并差异**：只用 `data-bridge/candidate/` 的表和导表器。依次取 `level-cap`、`skill-unlock`、`skill-loadout`、`skill-runtime` 的 `Assets/Scripts/**` 补丁及 `skill-loadout/SkillLoadout.cs`，再套 [entry.patch](entry.patch)。它只改 `AdventureSession.cs`：`Enter` 和 `EnterWorldRoute` 入场时用同一构筑和不可变装配建立战斗与输入快照；`session.BuildCommand(x, y, Input.IsPressed)` 供首个固定 tick，后续 tick 只传 x、y。`RetryRoom` 同步清空会话事件队列。对照实测去掉清队列一行，未消费的 `ActionStarted` 穿透重试，报 `retry left a stale session event`，退出 1。

**实测路径**（[CombinedTests.cs](CombinedTests.cs)）：合成 v1 旧档读入，拒绝未学装配和三槽施放，保留旧档字节；离场保存为无装配字段 v2，重开同角色。按候选 `ExperienceLedger.csv` 必经 XP 和 `SkillPlan.csv` 跨级节点分批执行 `TryCommitAtomic` + `AddExperience` 并重读，依次在 Lv20、40、63、80 学到旋风、招架、天落、刃风。天落门槛为 60，首领奖励一次跨至 63。

- 普通入口：非默认排位，真实巡山偶冲锋，未精准挡时 F 不放；精准挡收招后 F 招架 323→311 MP、重试 G 天落 323→277、重试 H 旋风 323→291。未学刃风不能替换 G，升级后仍保留三槽。
- 安全替换 G 为刃风并重开，世界路线 `mountain_trial` 入场：天落变为未装配，G 刃风 388→328 MP，冲锋受击取消，保留消耗和冷却，无迟发命中。重试恢复资源、清除动作、短按、冷却和旧事件，战斗锁仍在，角色档字节不变；再次 G 扣蓝且命中，离场重读仍为招架／刃风／旋风。

用真实 `ActionInputBuffer` 提交动作意图，未改物理键、`Listed=false`、HUD 或 Unity 入口。未验证 v3、装备适配、完整章节发奖或实机。无正式工程改动、无 Git 提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界仅留此交接，项目总交接由主会话负责。
