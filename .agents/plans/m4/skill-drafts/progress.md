# M4 技能草案 · 2026-12-25 · 已完成隔离验证，待主会话评审

只写 `D:/dnf/.agents/plans/m4/skill-drafts/`。见 [README.md](README.md) 的时序、战术和输入规则、[SkillPlan.csv](SkillPlan.csv) 的待审约束及 [report.json](report.json) 的八招对照。未接入正式表、导出产物、游戏或存档，未提交。

**差异**：`Animation.draft.csv` 14+12＝26，`Skill.draft.csv` 4+4＝8，`SkillSegment.draft.csv` 12+12＝24，`SkillEvent.draft.csv` 3+7＝10。四表仅追加，UTF-8 无 BOM，正式四表有 BOM，读取已兼容。现有四招和其余导出内容与临时基线相同。

**解锁**：沿用 `CharacterProgression.Unlocks` 的 `skill.<Id>`，`ProgressionService.RefreshUnlocks` 去前缀写 `profile.unlockedSkills`。Lv20 `swordsman_whirlwind` 旋风、40 `swordsman_parry` 招架、60 `swordsman_skyfall` 天落、80 `swordsman_edge_storm` 刃风。核对成长草案及必经台账的跨级奖励分别为 `c2_q02_dispatch`、`c3_q01_tide`、`c3_c04_boss`、`c4_q03_beam`。只按已提交等级解锁；无隐藏路线不能要求 C3 首领战使用天落。正式导出保留 Lv1–10，90 级曲线仅外部比对。

根目录复验（Python 3、Node、PowerShell 7.1+）：

```powershell
python .agents/plans/m4/skill-drafts/verify.py
python .agents/plans/m4/skill-drafts/verify.py --strict-art
```

第一条实跑 exit 0：脚本在本目录自动清理的独立副本执行原 `Tools/export-config.mjs` 基线和候选导出，拒绝 14 个内存反例。`Run-Timelines.ps1` 用 `TimelineChecks.cs` 与原 C# `SkillTimeline` 跑 8 招 × 空挥/全中，120 Hz 检查事件、结束 tick、有效时间冷却、0.75 倍冷却和重置。`--write-report` 经验证后刷新本包报告；无参数只复核。第二条按预期 exit 1：按 `Assets/Art/Characters` 下同名 PNG 检查，现有缺 16，新增缺 12，不能据此认定真实动画可播。

**边界**：回调只模拟是否命中；未测实际碰撞、敌人、平衡、Unity 或整局回放。`SkillPlan.csv` 不导表，`PreferredEmptySlot/Gate/WindowMs/BufferMs` 未实现。F/G/H 仍为隐藏保留槽；需统一审定四选三、角色装配持久化、输入冲突和 HUD，补 `CombatCommand/CombatAction/BattleSimulation` 的技能解锁检查、启动/扣蓝、冷却重置与短按缓存。招架须精准挡后完整收招，再给 300 有效毫秒手动还击资格；`Guard` 字段不能表达该条件。`Interruptible` 不会自行中止受击动作。确认前不可把候选行直接并入游戏。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界留本包交接，项目总交接归主会话。
