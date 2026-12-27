# Extend15 · Mirror → Pace → Summit

2026-12-27 上海，`D:/dnf`，交龙。Join15 原代理确认 Mirror 定版，2,063 件 `b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834`。以下为 `.agents/tmp/p4-game-extend15/merge-ru66bbzz/` 内两份私有 `Project`，只用合成存档、托管编译和本机回环。未启动 Unity 或 Player，未改上游、根工程或正式开关。

| 层 | 清单 SHA-256 | 变更及验证 |
|---|---|---|
| [Pace](Pace/candidate.sha256) | `44a257f3e45cb2b20023a9ecd4c8c48b67e015aaab3650cc76cc8019e63900c5` | 2,063 件，1,053 个唯一 GUID。[3 项替换](Pace/changes.patch)，[4 组检查](Pace/summary.txt)。 |
| [Summit](Summit/candidate.sha256) | `89b72fa0e651c57fef5fc880bf634e92c5e385d0810826e3b7216fbdd3aa9772` | 2,065 件，1,054 个唯一 GUID。[12 项替换、2 项新增](Summit/delta.sha256)，[8 组检查](Summit/summary.txt)。 |

手记沿用街区引路、支线和失败反馈，新增挑战、轻松及计数。两层各通过四程序集编译、533 项菜单检查、合奏回放和 [4,898 项手记断言](Summit/pace.txt)。末层[菜单联动](Summit/links.txt)共 585 项，含带追踪打开衣橱、图鉴、镇志再返回。托管夹具只记录文字、布局和输入，未验实机画面。

保留组队原槽与手令账本。单人开核默认关闭，测试定义 `P109_SOLO_ORDERS`，另加 `P109_SOLO_LIGHT` 仅单人轻耗。[两种价格](Summit/results.txt)各 229 套、1,832 组合，关闭时矩阵及 HUD 与 Pace 逐字节一致。[正式大厅](Summit/formal.txt)和[组队](Summit/orders.txt)重连通过；四种构建的版本 `1.3-party-1`、[扣费和贡献](Summit/baseline-raid.txt)逐字节一致。仅有上游三处未使用字段 CS0169 警告。

从项目根运行 `python -B -X utf8 .agents/plans/p4/game/Extend15/extend.py` 生成新目录；同目录下 `check.py <新目录>/Pace` 和 `check.py <新目录>/Summit` 分层复查。每层均有 `before.sha256`、`delta.sha256`、`overlay.zip` 和 `rollback.zip`。`replay.py Pace|Summit <父层Project>` 导出新树，传本层 Project 和 `--undo` 回退。[归档包往返](replay.txt)的路径相对 `.agents/tmp/p4-game-extend15/`。[证据](evidence.sha256)相对本目录。

本页兼支线交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
