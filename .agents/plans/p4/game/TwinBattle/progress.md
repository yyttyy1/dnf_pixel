# TwinBattle · 双职三案战斗移植

2026-12-28 上海。剑士 [BattleJoin](../../solo/BattleJoin/progress.md) 已冻结；双职尚待龙单独确认输入与放行。本组看到冻结记录后在确认前即启动了 `replay.py`，尝试中断时私有副本已完成。已向龙说明，暂只作预演，未交下游或认定正式候选。只操作本目录及 `.agents/tmp/p4-game-twinbattle/`。未启动 Unity 或 Player、未修改上游或真实存档。

父本为 [TwinTown](../TwinTown/progress.md) 的开发 Walk `4d97a42401bd…` 和单机 Solo `f74c4cb07721…`，各 2,077 件，入口差异 25 件。剑士原项目 `run-town02` 的 1,569 项输入摘要 `db7db0a47041…`。每入口替换 7 件，新增 7 个脚本和对应的 7 个 `.meta`；其余文件和 25 项入口差异范围不变。两个有入口差异且同时移植的文件仅改动战斗分发与清理。

剑士普通关卡接入 A/B/C，召唤师、练习、猎契、回响、终局、渡船和结算仍走原入口。剑士技能栏跟随现有生效耗蓝，并说明两套可补学技能。变形角色配合原有染色：绘制匹配的布片网格，沿用顶点、翻转、脚底锚点和分层次序，布片的单独小贴图从局部原点取样。未修改双职建档、技能学习及支付逻辑。

未冻结草稿兼容预演 `.agents/tmp/p4-game-twinbattle/compat-ggf75lr7/`：两入口全 14 个 C# 草稿通过临时托管编译。Solo 合成用例通过双职创建与读档、各自渡船/灯会、召唤师独立栏、剑士普通关卡七槽、补学两式、保留空 F 的 G/H、H 重绑、冷却和耗蓝显示，持续读取 HUD 未写存档。预演仅有已知 CS0169，不能代替冻结版四程序集、资源、终局和回退验收。

冻结输入 [SHA256SUMS](../../solo/BattleJoin/SHA256SUMS) 摘要 `7c7603693d66f510d6dbff93aa211365ff52809721b75d0c547dbc9bb36ad185`；预演目录 `.agents/tmp/p4-game-twinbattle/merge-n4g49ltm/`，内有各入口 `Project/`、`candidate.sha256`、`before/` 及对应清单、`delta.sha256`、`changes.diff` 和 `rollback/`。两个 2,091 件清单摘要为 Walk `9a6acf03174debc327731a86883eae64a20f31a8827118d4222fc2a3d59ff16b`、Solo `41132e9e094472fd3b3517ec8d820015e4e324afccbb43baf1216a2dfe5f8adb`。入口清单 `6a1b74e0aaee832652992a371f5379f9917520bb8148533c7f719c1c994f278a`。

两套四程序集各 1、389、49、10 份源码，均仅有原四条 CS0169。`qa/Solo/resources.json` 1,067 GUID；`qa/Solo/probe/run.log` 合成双职切换、渡船和技能栏通过，另以伙伴召唤、追击、冷却连按验证费用。`qa/Solo/finale/run.log` 各职业 229 套装配 × 两个入口、原组与混组各 8 种输入、六阶段各 18 次回响与 18 次试炼重试通过。两个实体回退分别还原父本全部 2,077 项。没有作人眼画面、操作或三类 Mod 实机验收。

收到龙确认后再归档或另行复放，转交独立复核：

```powershell
python -B -X utf8 .agents/plans/p4/game/TwinBattle/replay.py --approved <SHA256SUMS摘要>
python -B -X utf8 .agents/plans/p4/game/TwinBattle/replay.py --undo .agents/tmp/p4-game-twinbattle/merge-<实际目录名>
```

脚本默认只读 TwinTown `merge-m3pygf0l/` 和 `solo/BattleJoin/`。候选与备份均进入新 `merge-*` 目录。输入摘要、21 件白名单、四处双职分叉、两树编译与实体回退均受检查。完整实机界面、动作与操作仍待同版验证。

上下文用量与压缩阈值不可读取，无法精确判断 90%。本页为独占区阶段交接。
