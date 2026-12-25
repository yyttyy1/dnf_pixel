# M4 音效路由修正 · 2026-12-25 上海

已在[新副本](../../../tmp/m4-sfx-routing-fix/Candidate/Program.cs)编译验证。[逐项报告](../../../tmp/m4-sfx-routing-fix/verification.json)含两个版本实际输出、音色、输入摘要和检查名。[原候选](../play-audio-join/progress.md)保留。工程根目录复跑（Python 3、.NET 8 SDK）：

```powershell
python -B .agents/plans/m4/sfx-routing-fix/apply.py
```

**结果：退出 0。** 先用 [Probe.cs](Probe.cs) 编译只读来源的 `Program.cs` 副本测基线，再用修正版调用原 `Program.Main()`，S1–S8 / T01–T10 共 18 项通过。24 个 `SfxKind` 均与[音色库](../sfx-demo/bank.json)优先级相符（A 3 / B 14 / C 4 / D 3）；另核 18 个攻击、桥/钟、制作/升阶共 22 个明细。仅 `BreakFailed`、`RepairSuccess/Failed`、`DeliverySuccess/Failed`、`CraftSuccess/Failed` 从 D 调为 B。三类事务失败保留独立事件，实际共用 `UiError`。与音效组已同步。

[6 组附加回放](Replay.cs)按音色库的 `ms` 驱动 C# 声部记录器：

- 2 个预警声部保留最先落地的威胁；另 4 个按最低优先、同级最老抢占。低级不能抢高级，真实时长到期释放，未放行不排队，胜败清尾声。
- 仅实际放行的 A 触发音乐让位（×0.6，最近一次后 300 ms），重复或被挤掉的请求不延长。暂停、换场、静音、失焦、断设备及恢复都不补播。混音首次同步前无声。
- 修复、交付、工坊分别验证：拒绝绕过提交回执，失败/取消不播成功，下一次尝试提交才播；同请求跨局只响一次，无设备时已提交的结果不补播。

## 下次汇合

1. [apply.py](apply.py) 的 `patch(source)` 只转换内存字符串，输入是原汇合 `Program.cs`（LF），每处只允许匹配一次；源有变动先复核。直接运行只在 `.agents/tmp/m4-sfx-routing-fix/` 生成 `Baseline/`、`Candidate/` 及结果，输入摘要前后比对。取修正后的 `SfxRouter`、`BgmStateMachine.CancelWarning()` 和 [SfxOutput.cs](SfxOutput.cs)，不带两个测试入口；原始 `SfxRouter.Push` 兼容旧检查，单独使用不包含声部/事务守卫。
2. `new SfxOutput(resolve)` 的 `resolve` 参考 `Replay.cs`：`detail[kind][Detail]` 优先，缺省走 `join[kind]`，查 `cues` 返回 `Cue(id,ms)`。每次派发前 `Update(音频单调毫秒, mix, scene, paused, focused, device)`，不要推进战斗时钟。进入/重试调用 `BeginRound()`；按原固定步事件 `Push(e, 预警落地绝对步)`，未知落地步同级保留先到者。`Active` 表示应在播声部，`Played` 是累计放行记录；`DucksMusic` 表示 A 级资格，实际增益看 `MusicGain`。
3. 三类事务只走 `Result(round, step, op, request, attempt, outcome, detail)`，请求 ID 在会话内唯一，主动重试递增 `attempt`（从 1 起）；`Cancelled` / `Failed` / `Committed` 取调用方实际结果，勿从界面或按键推断。`Result` 的返回值只表示本次是否发声，不可作为结算结果。该离线记录器按会话保留记录，长时运行需按请求寿命回收。

边界：合成事件驱动真实 .NET 路由与原 BGM 状态机，暂沿用原阶跃增益，非 Unity `AudioSource`、真实事务调用或声卡听感；30/180 ms 让位包络、正式接线、实机密集试听和真人通关仍待验。未制音、未改正式工程、旧包、其他组、玩家档、数值或时钟，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由主会话维护。
