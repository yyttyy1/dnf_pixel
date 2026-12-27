# 37 · 旧工程与 Campaign 回归（2026-12-26 上海）

`Tools/Tests`、`Assets/Data/CombatConfig.json` 及旧规则源码保持原样。`Assets/Campaign/Runtime/DnfPixel.Campaign.asmdef` 采用 `autoReferenced: false`，新旧同名类应在不同程序集下执行测试。把旧脚本原样指向候选 B 时，旧输入用例认为 F/G/H 仍是保留键，旧养成编译清单欠缺 Input 源码，单独编译 World 时挂在 Campaign 的结算回调会触发 CS0649。旧测试不宜直接改绑到新配置。

原工程五个入口分别在独立 PowerShell 7 进程运行，`Run-TrainingTests.ps1`（SkillTimeline、TrainingRoom）、`Run-CombatTests.ps1`（CombatCore、InputMapping）、`Run-InputTests.ps1`、`Run-ProgressionTests.ps1`、`Run-M3Tests.ps1` 全部通过；未修改断言。合流后核对上述测试及其所用旧战斗、输入、养成、世界和配置无 Git 差异。

新增回归从项目根运行 `pwsh -NoProfile -File .agents/plans/p4/regression/replay.ps1`。最终版 2026-12-26 通过。`WriteLegacy.cs` 使用旧工程实际生成 v2 文件和改键；`ReadCampaign.cs` 用新工程规则读入副本，并在 90 级配置重跑原 `CombatCoreTests`。覆盖桥路救援、钟路普通通关、已消耗的铃绳、强化 +1 武器与预设、旧 U 普攻保留、技能槽启用及数字键保留、城镇两张通行掩模与出生点、v3 迁移与逐字节原档备份、关闭旧结算入口、重开幂等及陈旧写入被拒。临时样本仅在 `.agents/tmp/p4-regression/samples/<GUID>/`。此脚本在新进程内运行，避免 `Add-Type` 的同名类型缓存。

测试是独立 C# 规则层检查。仅模拟键盘 M 的下降沿，实际键盘、画面、存档导入界面和双机联机不在本组验证范围。未读取用户档或运行 Unity。上下文 token 用量或压缩阈值不可读取，无法精确判断 90%。
