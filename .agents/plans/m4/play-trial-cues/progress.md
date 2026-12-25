# M4 抹平者 · 六阶段试炼提示

2026-12-25，`D:/dnf`，`master` @ `ffbfc53`。隔离包已通过离线编译与真实规则回放，交唯一汇合者 `play-world-join`。基线 [19:42:55 六包版](../play-build-next/progress.md) 的 `Project/Assets/Scripts` 和 `Data/CombatConfig.json` 只读。本组只写本目录和 `.agents/tmp/m4-play-trial-cues/`；旧包、汇合目录、正式工程、玩家档均未写入。未启动 Unity、构建 Player、改音频或提交。

## 合流

复制六包版后在汇合脚本内调用 `runpy.run_path(str(m4 / 'play-trial-cues/apply.py'))['install'](scripts)` 一次，`scripts` 为 `.agents/tmp/m4-play-world-join/Project/Assets/Scripts` 的绝对路径。除该路径外只允许本组私有 `Project/Assets/Scripts`。先验入口和源码锚点，拒绝链接、重装、同名占位。**只增三份脚本**，无模板、探针或重放输入进入运行时：

| 相对 Scripts | SHA-256（本机字节） |
| --- | --- |
| [SoloTrial/TrialCueSignals.cs](TrialCueSignals.cs) | `3d646ed5c3f8cf5c6c9135c7a0d8242746ccf9c968f69254352efa813babb829` |
| [Adventure/TrialCues.cs](TrialCues.cs) | `d470d5ae0c56c6302dbdbdb1b6344023b3464260fda6f3e5f1e2ae75fe2cc19f` |
| [Adventure/TrialCueHud.cs](TrialCueHud.cs) | `d7bb07f6a199cec91899815dded228722f71e9ad6bfd5a9d2e70cec6d85d3a57` |

在 `Adventure/CampaignHud.cs` 两方法首行各加一句，置于原 `Panel` 之前。沿用 `OnGUI` 的暂停、练习、结果顺序和原胜利、写失败、重试结算路径。无需改 `M4Game.DrawStage`、命令、`TryDrain`、结局或计时：

```cs
// FightHud() 首行
if (game.InTrial) { TrialFightHud(); return; }

// ResultMenu() 首行
if (game.InTrial && game.Defeated && !game.Pending) { TrialFailureMenu(); return; }
```

`TrialGate` 本身已是 partial，新增 `internal` 只读 `Marks/NextPulseIn/OpensIn/TicksLeft`，沿用 `Active` 失效归零。`TargetX/Y`、`Failure`、生命蓝量、核心沿用现有属性。每次显示直接读当前帧；蓝耗取 `swordsman_break`，阶段名和类别取同一份 `CampaignTables.Cues`。起拍、错拍、折线、返照只显示真实 0/2 或 1/2；第二次有效命中后房间立即进入下一阶段。倒流只报本阶段还会到达的脉冲，最后 0.5 秒突出提示，已出线则提示等脉冲后归位。镜面换位依据实时脚点判断同线、上下及左右；留痕提示回中线攻核心。超时显示阶段与未达目标，击倒另报脉冲，按钮走原重试、回镇。基础动作标签、方向、重试与回镇均读现有路由，不启用额外技能。

## 复验

在仓库根运行 `python -B -X utf8 .agents/plans/m4/play-trial-cues/verify.py`。本轮退出 0，见 [逐阶段文本采样](../../../tmp/m4-play-trial-cues/run-5moq1ycx/hud.txt)。私有副本中先验安装后原脚本字节相同、错误路径/输出冲突/重装均拒绝，再仅在该副本按上文接两处。使用本机 2022.3.62f3 的 Roslyn + UnityEngine 引用离线编译全部运行脚本；另由 PowerShell 7.4+ 编译测试，截取真实 `FightHud/ResultMenu`，替身仅供输入和界面捕获。沿用 `unity-join/Probe.cs`、`journey` 追斩 AAA 与 `TrialInputs.cs.in` + `solo-trial/TrialChecks.cs` 实际指令；从私有新档走完 16 房、36 次结算，再进试炼。

- 正反次序 `Y=444/556` 均通关；折线、返照逐帧核目标脚点和 `X=620→755`、`755→620`，每轮六次开窗、四次首印。追斩输入第 1953 tick 余 59.2 HP，原追斩装备换用格挡输入第 2111 tick 满血（不是切换守势装备）。
- 倒流第 179/180 tick 分别剩 0.01 / 1.50 秒；第 720 tick 后不报不存在的第五次脉冲。临近脉冲和两次镜面换位后暂停，累计 1500 ms 的测试输入不推进房间、不改变提示。六阶段分别超时、真实脉冲击倒，改键重试和点击重试都清除印记、脉冲、失败、目标及计时残留，恢复生命蓝量和核心；主档、备份和内存编码保持不变。
- 验默认、改键 `J/K/L/I/T/E/P`、左右 Shift/Ctrl 长标签、PgUp/PgDn 换线，旧 X/R 失效。已装三槽时 F、改绑 Q、G、H 均不施放。胜利后额外 tick 与重试不重复发信号；首次锁住测试档 `.tmp` 导致保存失败，保留同一请求重试成功，再战与旧票均不重复落档，重载只有一个结局标记。

布局按现有居中 1280×720 GUI 在 640×360 显示，脚下条依赖试炼继续全场居中取景；若更改战斗镜头须复核位置。矩形越界、重叠及估算字宽通过，字体、颜色、实机手感仍待汇合后的真人检查。纵深提示与 `TrialRoom.Hit`/`TrialPlayer.Pulse` 当前 ±32 判定一致，后续改规则需同步。token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主会话汇总。
