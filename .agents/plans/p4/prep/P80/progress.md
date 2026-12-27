# P80 · v1.2 契灵换阵接线

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。交 P81–85、P88 和 V12-Join。**只读基线**：`.agents/tmp/p4-prep-p80/build-ad63cws_/Project`，父级 `candidate.sha256` 共 2,365 项，SHA-256 `db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0`。此指纹只含换阵基础层，**不含 P79、P81、P82**。`build-yc3yvqz9` 缺远征新剑招判定（`RaidFighter` 槽位参数及 `RaidFrame.LiftContacts`），没有候选清单，已作废，勿取。

## 下游接入与回退

1. 在自己的 `.agents/tmp/p4-prep-*/…/Project` 新建未冻结、无链接的完整工作副本，父目录不得带 `candidate.sha256`。起点为 J30 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` 或 P78 `f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50`。输入见 [inputs.sha256](inputs.sha256)（相对 `.agents/`）。
2. 在根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P80/join.py <Project路径>`。J30 先自动接 P78（含 P38、手记），再依次接 P39 → P40 → P41 → P60 → P70。保留队伍禁行优先于技能页、技能页优先于手记的输入顺序。相对 P78 [变动 94 项](changes.sha256)，改 21、新增 73。直接复制上述 `db4641b2…` 基线时跳过此步。
3. 需要组队及单人能力页时，**在后续 HUD 修改前**运行 `python -B -X utf8 .agents/plans/p4/prep/P80/modes.py <Project路径>`，一次串接 `P79/join.py → P81/join.py → P82/wire.py`。[25 项净差分](modes.sha256) 单独核对，不重复贴包。两个脚本均可用 `run_path(脚本路径)['apply'](project)` 调用。保留 P82 的 `SoloTrialBar(181)`。后续契灵合奏与耗蓝调整交 P95，保留本版原配对照。
4. 冲突即停止，弃用该工作副本。撤模式层重取 `db4641b2…`；撤换阵回到 P78 与迁前档。原验证目录 `rollback/Project` 已还原 P78 全部 2,292 项。正式依赖与同版验收按 [links.csv](../../journey/future/links.csv) 执行。

## 已有实测与复验入口

从根目录执行 `python -B -X utf8 .agents/plans/p4/prep/P80/verify.py` 可从 J30 重建；追加 `--project .agents/tmp/p4-prep-p80/build-ad63cws_/Project` 可只读核验现成基础层。默认在个人临时区新建 `verify-*`，比对既有证据；不要带重录参数。完整留档在 `.agents/tmp/p4-prep-p80/verify-h5jd959v/`，与包内 [evidence.sha256](evidence.sha256) 同摘要 `fd335e0d7ed6ca4b1848cc254f247ad83bb0224643cbd6cce3d71e2265820107`。

- C# 9 基础层 245 源及模式层 249 源均编译成功，各有 `M4Game` 三条 CS0169 未用字段警告。原验证覆盖不完整 P78、末层声音文件碰撞、冲突恢复及重复安装拒绝。
- [基础层记录](results.txt)：双职各 229 种槽序重开、各 1,832 组改键输入；[键盘夹具](KeyboardRun.cs) 从道场 K/J 选装到接力阵，验证缓存、暂停、折返、踏垒、画面与声音事件、重试和返镇不改档。三阵 36 场及 36 次静音重试、108 组反例，覆盖 21 个反馈键；[8 份回放](replay.sha256) 与 P39/40/41/70 逐字节一致。
- [模式记录](mode-results.txt)：双职各 229 种槽序过两道单人入口，每职回响与终局各 18 次重试；组队各 229 × 8 组按键、18 次权威施放、错版/错席/错构筑拒绝、6 次断线重连及 4 组旧配通关。单人矩阵和 HUD 与 P82、组队结果与 P81 一致。模式实测在独立源码副本，未冻结为另一份完整工程。

收尾只读核对 10 项证据、123 项输入、两份 2,365 项基础层、94 项变动、25 项模式差分、回放及回退目录，均相符；未重跑原实测。合成档、模拟键盘采样、HUD 调用记录和本机回环只作开发证据。Unity/Player、实际画面与听感、实体双机、真人及正式同版签收待验。仅补本页，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
