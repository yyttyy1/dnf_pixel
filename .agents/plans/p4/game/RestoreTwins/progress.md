# RestoreTwins · 从 Git 复建双职单机开发本

2026-12-27 上海，`D:/dnf`，`master`。从提交 `67a638d096e09d6940ceb34128be915aa57aad00` 独立复建成功。[逐层记录](verified.txt)里的 SHA-256 是各层完整清单的摘要。本轮只验证源码与资源复建，未启动 Unity 或 Player，未使用存档、成品或其他临时工程。

| 独立副本 | 实体回读 | `candidate.sha256` 摘要 |
| --- | ---: | --- |
| [WalkJoin 父本](../WalkJoin/candidate.sha256) | 2,065 件，103,445,510 字节 | `7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7` |
| [Win15Walk 单机本](../../solo/Win15Walk/candidate.sha256) | 2,065 件，103,439,783 字节 | `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f` |

[replay.py](replay.py) 从同一提交取冻结脚本和全部输入。复用 [archive](../../archive/restore.py)、[Restore](../Restore/rebuild.py)、[RestoreNext](../RestoreNext/next.py)，按 J34 → V11–V14 → Merge14/Hub、Market → Join15/Party、Town、Mirror → Extend15/Pace、Summit → WalkJoin 顺序验算。仅在新建的 WalkJoin 上用 [Win15Ready/entry.py](../../solo/Win15Ready/entry.py) 计算修改，逐项对照 [Win15Walk 增量](../../solo/Win15Walk/delta.sha256) 和完整清单，另写新本。

在仓库根执行，使用 Python 3.13.2。每次换新目录名；第一行复建两本，第二行仅重建供回退的父本。

```powershell
python -B -X utf8 .agents/plans/p4/game/RestoreTwins/replay.py twins-new --ref 67a638d0
python -B -X utf8 .agents/plans/p4/game/RestoreTwins/replay.py rollback-new --ref 716a0619 --parent-only
```

输出在 `.agents/tmp/p4-game-restoretwins/<新目录名>/`。成功退出且有 `verified.txt` 后，取 `Win15Walk/Project`；回退直接切至同级 `WalkJoin/Project`，或取第二行的新父本。两者分别带完整清单，勿在原目录反贴差分。旧提交 `716a0619` 缺 `solo/Win15Walk/candidate.sha256`，用它跑全链会明确报缺件并退出 1；重用已有目标同样退出 1。

实测目录 `twins-67a638d0` 和 `parent-716a0619`。另从磁盘逐件重算三本共 6,195 项，均匹配对应 Git 清单，两份父本一致。单机本仅替换 25 件，与 [原适配补丁](../../solo/Win15Ready/changes.patch) 逐字节一致；其余 2,040 件含[保护清单](../../solo/Win15Walk/protected.sha256)的 26 件全部保留。此页兼本支交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
