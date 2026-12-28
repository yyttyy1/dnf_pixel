# TwinBattleCheck · 双职战斗离线预检（待候选）

2026-12-28 上海，`D:/dnf`，`master` 基准 `9a42861f`。**目前只验证了新探针和旧父本，尚未对双职战斗候选执行预检。** [移植组记录](../../game/TwinBattle/progress.md) 标明私有副本只作预演。等待龙确认双职单机候选，移植组将 `candidate.sha256`、`delta.sha256`、`before.sha256` 归档到 `game/TwinBattle/Solo/` 后，由本组执行下方第二行。剑士单职冻结摘要不能代替双职候选摘要。

本组独占 `solo/TwinBattleCheck/` 与 `.agents/tmp/p4-twinbattlecheck/`。复用 [TwinBuild](../TwinBuild/progress.md) 的三份脚本（按 SHA-256 固定版本），仅本进程替换输出目录、差异检查和附加探针。无构建或发布入口。未运行 Unity 或 Player，未改源项目、原脚本、真档、旧包或共享记录，未回执、提交。

## 已验证

`--legacy`：只读 [TwinTown/Solo](../../game/TwinTown/Solo/candidate.sha256) `f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f`，2,077 件前后相同，且拒绝将其当成新树。原 29 件城镇差异和 201 件构建差异清单、[剑士 21 件覆盖文件](../BattleJoin/SHA256SUMS) `7c7603693d66f510d6dbff93aa211365ff52809721b75d0c547dbc9bb36ad185` 均已核实。`legacy-p1koa98q/probe/` 仅编译托管探针（385 源，三条原有 CS0169），[结果](legacy.txt) `60330ed46b697527a3442f41dcccdcd9453117e25b301674b432052733099bcd`。

- 原 `Win15Ready/Solo.cs` 合成旧档哨兵、默认剑士、新建召唤师、两职重开、改键、活动各自首通及闭网均通过。
- [Probe.cs](Probe.cs) 按 P35、P65、P66 四份样例共 42 件，明传 `mock/DuskBell/TwinJourney15/local-appearance`。剑士十张补片、召唤师配色、居民 `granny/03B`、镇景四处均加载，跨职业拒绝、重新加载、单独卸下剑士后其余选择和合成档不变。只验证选用和持久化，未验画面。
- C1-01：六份独立合成档升至 50、装配、重开、进场锁槽。缺伙伴不扣蓝且无冷却；三伙伴出场及六招施放后逐一核实扣蓝和冷却。铃鸮出场自带截击，为避免满级清房，探针先背对敌人再转回。各招支付结果见 `legacy.txt`。

## 待执行

```powershell
python -B -X utf8 .agents/plans/p4/solo/TwinBattleCheck/offline.py --legacy
python -B -X utf8 .agents/plans/p4/solo/TwinBattleCheck/offline.py --source .agents/tmp/p4-game-twinbattle/merge-<目录>/Solo --pin <龙核准的Solo清单摘要>
python -B -X utf8 .agents/plans/p4/solo/TwinBattleCheck/offline.py --undo run-<目录> --pin <同一摘要>
```

第二行会新建 `run-*/`。限增 7 份脚本和 7 件元数据、换 7 件，六份移植稿与单职不同，城镇/战斗共用两件，预期 2,091 件中相对 EchoJoin 有 48 件变化。检查名册与职业分流、三案入口、染色布片与剑士网格顺序、离线包、四程序集、原音频资源、六招、Mod 及终局，复用原 10 类拒绝项并新增 16 项。原 `rollback/` 和单独 `restore-*/` 均须逐件恢复。本次通过以 `run-*/accepted.json` 和对应 `preflight.json` 为准；若中断不要把部分结果当成通过。第三行可再还原至一个新的同级目录。

原有同版实机、独立身份、名册、菜单五景、城镇与战斗三案、职业终局、声音导入、闭网与档案隔离等放行要求保留。未经同版实测不能报告显示、听感或操作通过。本页兼阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
