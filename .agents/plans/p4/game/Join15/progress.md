# Join15 · 三层合流已封存 · 2026-12-27 上海

交龙和 Extend15。以 `.agents/tmp/p4-game-join15/merge-4c1n2mzv/Mirror/Project` 为只读父本，**2,063 件，清单 SHA-256 `b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834`**。从 [Merge14/Market](../Merge14/Market/candidate.sha256) 1,917 件 `460f6e54…` 顺序覆盖，无删除。Party 对 V13 取增量；TownMod（已含 SkinJoin）和 [V15 修正](../V15/Fix/candidate.sha256) 分别对 V14 合并 5 及 8 处同改文件，保留组队协议 `1.3-party-1`、寄售、镇景入口与终击按键隔离。未接 Pace15 或 Summit15。

| 同级目录 | 增改与完整清单 | 还原输入与代码对照 | 离线实测 |
|---|---|---|---|
| Party | [4 新 12 改](Party/delta.sha256) → [1,921 件](Party/candidate.sha256) | [增量](Party/overlay.zip) · [代码](Party/changes.patch) | [11 项](Party/checks.txt) |
| Town | [63 新 14 改](Town/delta.sha256) → [1,984 件](Town/candidate.sha256) | [增量](Town/overlay.zip) · [代码](Town/changes.patch) | [12 项](Town/checks.txt) |
| Mirror | [79 新 22 改](Mirror/delta.sha256) → [2,063 件](Mirror/candidate.sha256) | [增量](Mirror/overlay.zip) · [代码](Mirror/changes.patch) | [19 项](Mirror/checks.txt) |

末层四组联编通过（1 / 375 / 49 / 10 源，原有四项 CS0169），1,053 个 GUID 唯一。双职界面 265 + 268 项、寄售 77 + 78 项、组队 3,664 种按键组合、旧协议拒连和[原团本三断重连](Mirror/raid.csv)均过。双职试衣镜、六居民、三类外观共存、灯会 12 路和 [270 组镇景](Mirror/styles.csv)通过；手记 2,272 + 778 断言、雾渡 8 档 93,339 断言和合奏对照一致。验收驱动适配新版菜单、读档版本和依赖；`checks.txt` 标明各项最终通过目录，未引用旧版实测代替本版。

双影馆[单人 252 项](Mirror/solo.tsv)、大厅 11 项、[同机 TCP 30 组](Mirror/pairs.csv) 42 胜 30 败 18 次短断，[156 轨](Mirror/review.csv)无缺拍，304,969 次断言。换房主均验证客席离队后第 1,279 拍终击 X 未开回看，松键再 Z 得名牌。仅 .NET 8 托管替身、合成档和本机回环；未启动 Unity/Player，真人、实体双机与 J35 未验，双人发布入口仍关。

`D:/dnf`，核验时 `master@e4fd40ef32`，未写 Git。根目录执行 `python -B -X utf8 .agents/plans/p4/game/Join15/build.py --replay .agents/tmp/p4-game-merge14/join-35w1p2lm/Market/Project`；可替换为 `.agents/tmp/` 下相同清单的 Market 副本。`replay-_edrtwjl` 已[重建并回退](replay.txt)，每层四件归档逐字节一致。逐层用 `python -B -X utf8 .agents/plans/p4/game/Join15/verify15.py <新目录/Mirror>` 验收，末参数也可换为 Party 或 Town。代码回退取对应层 `rollback/Project`；V15 合成档升级、拒绝降写、迁前备份重开通过。退版应保留新档和待领，旧读取器仅用迁前完整备份副本。

[23 件证据](evidence.sha256) `d0e888acfb65fbfa821eef483d23b7e6cbc8672dc27cafbfad00d61ed58149be`，相对本目录。本页兼独占区阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
