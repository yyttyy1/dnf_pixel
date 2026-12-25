# 2026-12-25 19:17 上海 · 章节招架实战回归

`D:/dnf`，`master` @ `ffbfc53`。用 `unity-join` 17:36 隔离工程的控制逻辑跑通 9 例；没有发现需要移植的修正。未改上游、时窗、数值、正式工程或玩家档，未提交。适用《版本详细计划书》§6.2 第三章资源机制、§6.3 固定种子回放的一项专项核对。

在根目录用 PowerShell 7.4+ 单跑，默认读取 `.agents/tmp/m4-join-review/Project/Assets/`。下一版若有相同结构，用第二条指定 `.agents/tmp` 下新包名。

```powershell
pwsh -NoProfile -File .agents/plans/m4/play-parry/verify.ps1
pwsh -NoProfile -File .agents/plans/m4/play-parry/verify.ps1 -BuildName m4-play-build
```

`verify.ps1` 只在独立进程编译生成工程的 C# 控制/规则源码。每次独立存放测试档、键位、`sources.sha256` 与 `report.json`，失败抛错。17:36 版实测副本见 [report.json](report.json)，原始目录 `.agents/tmp/m4-play-parry/37ef5bc9f7f44a38a973515cb344d0b3/`。核对 `inputs.json` / `Assembly-CSharp.dll` 摘要与原包记录一致；实际编译的 `CampaignControls.cs` SHA-256 为 `0726CA99C4634E513320C211FCD9AF5BEDCA5944762482EA7061D00A02CE70D8`，`CombatConfig.json` 为 `59CD4D94707FF303003CE3F4FF334C03D1A25834CB46E24016D16C52C6C3C8C2`。

`ParryProbe.cs` 只替换硬件键盘。新档种子 20261224，追斩装备、标准线 AAA；制作/装备按 `journey/report.json` 第一条路线调用服务，普通房用 `BattlePilot` 生成模拟按键。所有进房、交付、战斗、暂停与重试都经 `CampaignControls.Frame → InputRouter.Poll → Campaign`。Lv1 拒绝装招架；Lv40 在镇内用 HUD 同一 `Campaign.SetSkill` 装 G，默认键实测成功后由 `InputRouter.Assign` 改 Q。按例重开读档，Z 进入真实 C3-02 回流堤，房内不能卸招。没有给经验、摆怪、改站位或写入战斗状态。

**可复现输入**：120 Hz，按 Z 后第一步记为 1，保持初始位置。第 107 步右+D，119 步正面精挡截潮突槌。回风守结束时守堤者已穿到身后；第 157 步左+G（改键后左+Q），169 步收到 `Hit / swordsman_parry`，守堤者 `c3-02-hammer` 660 → 527.2；消耗 12 MP，进入冷却。132.8 是该角色构筑下的实伤，报告中 3650 ms 是起手为第 1 步、第 15 步采样的剩余冷却。

| 实测 | 结果 |
|---|---|
| 默认 G；R 后改键 Q | 各起手一次、命中一次 |
| 第 91 步 D，仅普通挡；收招后 Q | 不触发 |
| Q 提前 11 / 10 步 | 第 146 步失效；147 步缓存，157 步起手，169 步命中 |
| Q 延后 35 / 36 步 | 第 192 步起手，204 步命中；193 步已失效 |
| 窗口打开后零步 Q、Esc 暂停、暂停中 Q、Esc 恢复再 Q | 暂停中战斗时间、守冷却不动，资格清除，恢复不反击 |
| 改键后原 G，再零步 Q | 157 步 G 无效，Q 存到 158 步左转起手，170 步命中 |

所有未触发例均无扣蓝、冷却、目标掉血。最后一次改键反击后等真实战败，R 恢复双方满血、玩家满蓝、零冷却与无招架资格；各例及重试后章节档字节与入房前一致。R 后再次完成反击并清房，推进到 Lv90，共 16 房、36 次领取。为测试终局，保留 G 位招架，跳过 C4-03 换刃风。F/Q/H 对应旋风、招架、天落，试炼首次与超时 R 后均为 `PendingReview`，命令不携带额外技能，实按三键无动作、不扣蓝，D 仍能守。

此记录仅覆盖上述隔离源码版和输入模拟。未启动 Unity Editor、Windows 播放器或测试真人键盘、UI 点击、表现与手感；未复测终局通关、未宣称下一包通过。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由主会话负责。
