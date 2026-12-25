# 暮铃道场 · 清场伤害字候选

2026-12-25 13:56 上海，`D:\dnf`，`master` / `ffbfc53`。候选和复验通过，待主会话与 U2 合并。仅写此目录，未改正式工程、其他包或玩家档，未提交。

**交付**：[差分](training-flash.patch)（`TrainingHud.cs`，+4/−3）、[逐点对照](trace.csv)、[Unity 探针](FlashProbe.cs)、[复验脚本](Run-Flash.ps1)。`trace.csv` 末两列是两个 `UnityEngine.UI.Text` 对象在层级中的有效内容，`-` 表示未激活。`tick` 只计实际推进的房间步数；暂停和终局验证不增加它。

`TrainingRoom.Tick` 在波间只扣换波时间，胜败后直接返回；`TrainingTarget.Advance` 不再消耗 `FlashMs`。原 `TrainingHud.TargetInfo.Draw` 只检查 `FlashMs > 0`，因此末击文字滞留。副本向 `TargetInfo.Draw` 传入 `room.Phase == RoomPhase.Fighting`，只在 `show` 上追加该条件。**保留原计时值**，不调用额外 `Tick`、不补时、不推进战斗、不清除目标状态。暂停时阶段不变，仍保留冻结画面。血条位置与飘字坐标由 U2 负责；若 U2 也改此方法，手合 `fighting` 入参及显示条件，别覆盖排版。

| 实测路径 | 结果 |
|---|---|
| 按 S3 的首波 61 步向右、3 次每隔 90 步出招 | 第 91–99 tick 顿帧保持 412.6667 ms；100 恢复为 406.6667，101 单扣一个有效步，151 已自然消失。两版战斗中可见文本和坐标逐步相同。 |
| 最后一击、波间 | 第 271–311 tick，桩已 0 血，两版连续 41 步（约 342 ms，含顿帧）显示 12。第 312 tick 进入波间，`FlashMs = 139.9999`，原版显示 12 至至少 419，候选自 312 当步撤字。421 第二波已换新桩。没有吞掉末击反馈。 |
| 暂停、恢复、重练 | 第 100 和 312 tick 各暂停，连续 120 次带攻击输入的 `TrainingGame.Update` 后恢复，时间、伤害字、位置保持，输入无残留。胜利、战败、命中顿帧内暂停时分别重练，均立即回到首波 36 血、3 心、0 命中、0 时间，两槽均无旧字。 |
| 三波无伤通关 | 第三波第一桩收招后仍在战斗，1403 tick 仍正常显示 12；第二桩 1796 命中，1837 胜利，14 击 3 心，139.9999 ms 残值只在原版显示。 |
| 二波受击战败 | 机关扣心及脉冲正常；1140 tick 命中，1162 战败，存活桩 36 血、残值 298.3332 ms，原版仍显示 12，候选隐藏。胜败各追加 240 次带移动和攻击的 `Tick` 及 240 次攻击 `Update`，时间、位置、命中、心数、技能时间、闪烁、预警、脉冲和受伤时间保持冻结。 |

从仓库根目录用 PowerShell 7 复验，脚本先检查差分，仅对本包忽略目录 `.probe/` 内的副本应用：

```powershell
git apply --check .agents/plans/m4/training-flash/training-flash.patch
pwsh -NoProfile -File Tools/Tests/Run-TrainingTests.ps1
pwsh -NoProfile -File .agents/plans/m4/training-flash/Run-Flash.ps1 -Unity 'D:/Unity/2022.3.62f3/Editor/Unity.exe'
```

实测 `PASS SkillTimelineTests`、`PASS TrainingRoomTests`、`PASS training-flash`，Unity 退出码 0。独立 Unity 2022.3.62f3 `-batchmode -nographics`、Edit Mode，使用项目实际 `CombatConfig.json`、`TrainingRoom`、`TrainingGame`、输入路由和两套真实 UGUI HUD（原版仅改类名以便同编译）。只用 `PlayerCommand` 推进规则；经动作缓冲触发暂停/重练，直接调用 `SetPaused(false)` 恢复以免额外消耗编辑器帧时差。测试键位路径锁定在 `.probe/input.json`；演员、背景、木桩用临时对象，未进行 Play Mode、渲染截图或真人键盘验收。编辑器启动日志有许可握手重试及两条 `SUCCEEDED(hr)` 断言，随后成功解析授权，探针执行无异常；不据此认定图形环境通过。

token 用量或压缩阈值不可读取，无法精确判断 90%；主会话统一维护项目交接。
