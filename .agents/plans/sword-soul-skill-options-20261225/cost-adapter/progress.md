# 消耗与冷却 · 隔离适配层

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。按[版本计划 §9.4](../../../../docs/版本详细计划书-v1.md)联验 A15、B8、C7。**30 组可注入外部参数，正式绑定仍为 0 组。** [机器表](report.json)按 `skills[ss_…]` 查询。`resourceStatus` 保留原规则的 17 个 `NO_HOOK`、13 个 `UNBOUND`；`bindingStatus` 全部为 `UNBOUND`，`mpCost` / `cooldownSeconds` 均为 `null`。`fixtureStatus: PASS` 只表示测试参数下通过。

项目根目录运行（Python 3.10+、PowerShell 7.1+）：

```powershell
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/cost-adapter/check.py
```

[检查脚本](check.py)只读 [catalog.json](../catalog.json)，复用[计时组读取函数](../skill-timeline-probe/check.py)准备原始分段与事件；[内存编译](replay.ps1)使用原项目战斗类、[EventBridge](../event-bridge/EventBridge.cs)、[CostAdapter](CostAdapter.cs) 和[测试夹具](Fixture.cs)，比较运行前后输入对象。`--write` 成功才生成本包报告；无参复跑比对报告，仅重写[本机轨迹](../../../tmp/sword-cost-adapter/traces.json)。

## 调用约定

`CandidateReplay.CostAdapter` 每个隔离角色一份。构造参数依次是 `check.py` 的 `prepare()[0]` 所示条目数组、起始 MP、按 `ss_` 键传入的 `IReadOnlyDictionary<string, Binding>`。`Binding(decimal? mpCost, float? cooldownSeconds)` 在入场时读取，参数缺任一项或整组缺失时拒绝起手，`CooldownMs(id)` 返回 `null`。外部明确传双零才允许同时免费且无冷却；源表占位零和文字建议均不作输入。负值、非有限或毫秒溢出的冷却、负成本、非候选绑定键和 D 组绑定键均拒绝构造。

| `TryStart(id, intent)` | 范围 | 语义 |
| --- | --- | --- |
| `Cast` | 27 个 `action` | 普通施放，包含格挡等无攻击判定动作 |
| `EnterStance` | `ss_flow_stance` | 只验起式，不授予派生状态 |
| `AttackChain` | `ss_li_gui` | 仅候选连段入口，不替换正式普攻 |
| `PlaceField` | `ss_kazan_field` | 只验起手，不产生领域效果 |
| 无施放入口 | D 组 22 条 `supportOnly` | 被动、精通、状态和反应均返回 `SUPPORT_ONLY`，不分配时间轴 |

未知 ID 或 `swordsman_` 源键返回 `UNKNOWN_ID`。类型不符、禁用、缺绑定、冷却中、MP 不足或时间轴忙分别返回 `WRONG_INTENT`、`DISABLED`、`UNBOUND`、`COOLDOWN`、`INSUFFICIENT_MP`、`BUSY`。通过后由原时间轴启动冷却，按 `STARTED` 恰扣一次，共享角色 MP。同招重启遵守原取消窗，异招忙时拒绝。`Advance` 直接接收调用方步长，沿用原 [BattleSimulation](../../../../Assets/Scripts/Combat/BattleSimulation.cs) 的活跃/闲置时间轴推进方式，事件仍用原 `swordsman_` ID，回调只读。`CancelCurrent()` 停动作但不退费、不清冷却。`SetEnabled(id, false)` 只停本组，重新启用不刷新冷却。`Retry()` 恢复初始 MP、清全部施放和冷却，保留禁用项和递增的施放编号。

## 已验证与限制

首次 `--write` 与无参复跑均退出 0，机器表与实测一致，本文 13 个本地链接均可解析。

- 仅夹具借用[计时组对照](../skill-timeline-probe/report.json)的 25 MP / 8 秒；另一组用 7 MP / 0.5 秒区分参数串用，另测显式零冷却和双零。30 组逐个检查缺参、24 MP 拒绝、成功起手、重复输入、异招争用、取消后不补发、到期前 1 ms 拒绝及到期重启、重试中断、单独禁用和恢复。D 组 22 条分别尝试所有入口并拒绝。
- 逐组重试后全命中回调路径共 147 条，段号、事件序、类型逐条比对[事件桥报告](../event-bridge/report.json)；推进至 7999 ms 后各组剩余冷却均为 1 ms 加对应命中顿帧，未按判定、音画或位移重复扣费。未模拟真实碰撞、输入前置、跨招派生、姿态保持、退款、联网或持久化。
- 仅本包及 `.agents/tmp/sword-cost-adapter/` 写入，未改原表、原适配器、正式工程、数值、游戏时钟、存档或旧包，未开 Unity、送选或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由主会话维护。
