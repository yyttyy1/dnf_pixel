# F4 · 首层结算与 850 ms 切房（2026-12-25）

**原版晚一刻，隔离修正通过。** `RoomCleared` 所在刻为 0。120 Hz 下第 101 刻仍应停留，第 102 刻应在第二层 `Fighting`。实际 M2、M3 的直接结算与存档恢复共 4 条原路径，第 102 刻仍为 `RoomCleared`，第 103 刻才进入（858.333 ms）。原因是 850f 连续减去 102 个 `TickMs` 仍有约 0.000563 ms 残差。隔离版将剩余时间改成整数刻，按 `Math.Round(850d / TickMs)` 初始化，四条均为第 102 刻，未调整断言或加宽容差。

复跑：在 `D:/dnf` 执行 `pwsh -NoProfile -File .agents/art/production-v1/F4/room-timing/run.ps1`。默认对照模式允许原版记录时序失败后继续检测修正，任一结算错误或修正版偏差均非零退出。单独加 `-Mode original` 检测原版，当前预期退出 2；`-Mode fixed` 只测隔离版，当前退出 0。数据见 [原版](original.json)、[隔离版](fixed.json)，内含上游 SHA-256。临时修正版只在本目录编译，不改正式工程或上游。

[RoomTiming.cs](RoomTiming.cs) 使用 `reward-controls/working/Assets/Scripts/Progression/AdventureSession.cs`、项目战斗与成长规则、`Assets/Data/CombatConfig.json`。关闭敌方 AI 并把目标置于攻击范围，实际普攻击杀；不写战斗阶段、倒计时或奖励状态。M2 / M3 分别不带 / 带 WorldService，均走普通第一层。每版 6 组中，保存失败和满包各阻断 204 次 Tick，计时冻结、无部分发奖；失败后仅原请求成功 1 次，连续重领被拒；满包放弃回镇再进入无旧奖励。存储为内存替身，退出保存单独计数。未覆盖 Unity 绘制、墙钟时长、首领胜利与玩家存档。

下一步：主会话决定是否采用整数刻改动，并在正式接入后用原版入口重测。当前仅为隔离候选。token 用量或压缩阈值不可读取，无法精确判断 90%。
