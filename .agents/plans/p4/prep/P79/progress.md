# P79 · C2 双人远征装配 · 2026-12-26 上海

D:/dnf，master@0ae590c。只在 P79 与 `.agents/tmp/p4-prep-p79/` 的开发副本完成。P78 之后增量 **10 文件**，已通过离线 C# 9 编译和本机 TCP 回环，交 P78 / P81。没有改正式工程、正式档、上游候选或提交 Git，不作为 C1/V11 同版签收。

## 接入

1. [输入清单](inputs.sha256)：J30 `ca5f03dd…`，取 J30 → 已补齐 RaidCore 七字段的 P78（含 P73/P38）`f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50`。在个人 `p4-prep-*/…/Project` 全新开发副本依次用 P78、[P79/join.py](join.py) 的 `apply(project)`；已有 P78 的副本只执行 P79。也可 `python -B -X utf8 .agents/plans/p4/prep/P79/join.py --apply <工作副本的Project>`。返回相对工程的增量摘要字典。先核对路径、候选冻结标记、硬链接、既有 8 源哈希及 P78 接口，冲突拒装；早期 P78 只改 96 项且漏掉 RaidFighter/RaidFrame 的输入已实际被拦截。安装前不写 `candidate.sha256`。
2. E2 帧格式和 21–23 三个槽位位元不变。`ExpeditionHall.Version = ExpeditionForms.Version`（`1.1-C2`）；握手同时绑定规则版本、实际 Campaign.json、安装时 CampaignTables.cs 摘要、房间与固定席角色。客席收到 Welcome，确认前也走 `RaidBuildLock` 校验两席；后续每帧核对本席锁槽、职业与招式归属。重连接受原构筑、原局号和原席；沿用原房主战斗对象。拒绝错职、未学、重复时给出中文原因。等级仍须 50 且四章完成；15/30 是剑招学习等级，未开放低等级远征。
3. 房主 `TryFreeze` 的两排真实槽位按名册次序传 `EraserRaid(config, seed, jobs, builds, slots)`。`ExpeditionForms.Playable` 仅给输入侧屏蔽不支持的槽，不重排、不改变保存或展示的槽。本版仅挑星、远岫于第六段开核后可施放；其他装配、旧召唤手令明确停用，J22 双剑练习注明不带装配。大厅、战斗 HUD 读当前按键、本职配置、快照冷却与 MP。P81 可在 P80 → P79 后扩展 [ExpeditionForms.cs](Runtime/ExpeditionForms.cs) 的 `Version/Supports/Hints/Roster.Matches` 及组队战斗，不改 E2 编码。P81 的联测结果以其交付为准。

## 复验与回退

在 D:/dnf 运行 `python -B -X utf8 .agents/plans/p4/prep/P79/verify.py`。读取上面已封存的 P78 临时候选，提取运行层、资源及数据到新目录；核 J30 离线驱动和 J56 编译器入口，检查末项冲突零落盘、[10 项差分](delta.sha256)，编译、回环、还原。指定 `--project <已接P79的私有Project>` 时仅复制指定输入到新目录跑回环。依赖本机 Python、.NET 8 和既有离线 C# 引用。无需启动 Unity。

- `run-ye3axet0`：235 源开发条件编译通过，仅已有 M4Game 三处 CS0169；167 源含渲染替身的离线驱动通过。[实测](results.txt) 7,249 次检查，随机席序与收包时机使每次检查次数可变。清单 [evidence.sha256](evidence.sha256) SHA-256 `ca56e8521bfd658157fb184151cb1e45eff5510b7d6c1283974c3a50a1fa0ee3`。
- 合成档，`127.0.0.1`。229 种剑士装配 × 8 掩码；错版本、错数据、错席、错名册、低等级五种真实握手拒绝；另测 14/29 级、未学、错职、替换已锁构筑、旧局号和错指纹。大厅、传送、故意失败、重试、六段击破、结算返镇重读 **8/8**：双剑、剑召、双召、未学两招的旧双剑各交换房主。每组开战后重连，双剑另在命中后断开客席并重连，共 10 次恢复。实测改键经输入路由，挑星与远岫命中分别第 12 / 23 拍，蓝量按表只扣一次、贡献 12 / 20、重连冷却继续；旧配零新招。640×360、480×900 检查 HUD 文本框边界，未验真实字体。旧配为合成旧装配，非旧程序混联。
- 可丢弃下游副本并从 P78 重建；本次按 10 项差分在独立目录还原原 8 文件、排除新增 2 文件，518 项运行文件逐项等于 P78（`rollback.sha256` 摘要 `bc089d1fa0aa4b9bf99d2d601d403eaf5e82b3cf11cb1a773226da3d66cb8ac5`）。旧程序仅配对应迁前档，保留新版档。J31 延迟抖动全矩阵、正式同版、Unity/Player 实机、实体双机与真人手感待验。token 用量或压缩阈值不可读取，无法精确判断 90%；本文件是独占阶段记录。
