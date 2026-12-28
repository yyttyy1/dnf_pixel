# RestoreEcho · 回响修正后的双职 Walk / Solo 复建

2026-12-28 上海，`D:/dnf`，`master`。在独立新目录 `.agents/tmp/p4-game-restoreecho/git-9a42861f/` 实测通过。[实测记录](verified.txt)中两份修正本和两份实体回退本各 2,065 项，全部匹配归档清单。每份修正本只增加 112 字节。两入口 2,040 项完全相同，另 25 项与[原单机入口增量](../../solo/Win15Walk/delta.sha256)逐件一致。

| 入口 | 修正本 `candidate.sha256` 摘要 | 回退匹配 |
| --- | --- | --- |
| [Walk](../EchoJoin/Walk/candidate.sha256) | `d0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501` | [WalkJoin](../WalkJoin/candidate.sha256) `7a043065…` |
| [Solo](../EchoJoin/Solo/candidate.sha256) | `986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4` | [Win15Walk](../../solo/Win15Walk/candidate.sha256) `e81a24b1…` |

从项目根运行 [replay.py](replay.py)，只需本地 Git 对象和 Python 标准库。脚本锁定提交 `9a42861f15455acffc51c848e74e02fadced4fb0`，禁用缺件自动取回。每次换新目录名，重名或越界路径均在写入前退出。

```powershell
python -B -X utf8 .agents/plans/p4/game/RestoreEcho/replay.py echo-new
```

结果位于 `.agents/tmp/p4-game-restoreecho/echo-new/`。仅以脚本成功退出、根下出现 `verified.txt` 为准。`parents/` 下的记录仅表示两份父本完成。取 `Walk/Project` 或 `Solo/Project`；如需回退，改用对应的 `Walk/rollback/Project` 或 `Solo/rollback/Project`，保留原目录。回退会撤销山门读取修正，主要用于对照旧版。

[RestoreTwins](../RestoreTwins/replay.py) 在本轮新目录从 J34 重建 WalkJoin 与 Win15Walk；[TwinSummon](../../solo/TwinSummon/admission.py) 在两本各自的 `Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs` 读完回响记录后增加一行 `p.market = MarketBook.Start(p);`。按[原补丁](../../solo/TwinSummon/admission.patch)、[改前](../EchoJoin/before.sha256)、[改后](../EchoJoin/delta.sha256)及两份完整清单逐一匹配。脚本回读修正工程，从读回的文件中移除该行，另建回退树并与父本清单核对。

实测重复目录名和 `../out` 均退出 1。仅验离线复建，未启动 Unity、Player 或触及实际存档。此页兼独占区交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
