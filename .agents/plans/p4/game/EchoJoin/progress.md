# EchoJoin · 双职回响读取合流

2026-12-27 23:08 上海，`D:/dnf`，核验时 `master@67a638d096`。两个独立副本已通过联编、读取冒烟和实体回退。输出根 `.agents/tmp/p4-game-echojoin/merge-w5n0bz4i/`。每本 2,065 项，清单指纹均为 `candidate.sha256` 文件的 SHA-256。

| 输出 | 原本 / 实体回退 | 修正后 |
|---|---|---|
| [Walk/Project](Walk/candidate.sha256) 双职开发 | [WalkJoin](../WalkJoin/candidate.sha256) `7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7` | `d0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501` |
| [Solo/Project](Solo/candidate.sha256) 双职单机 | [Win15Walk](../../solo/Win15Walk/candidate.sha256) `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f` | `986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4` |

[合流脚本](merge.py) 直接调用 [TwinSummon/admission.py](../../solo/TwinSummon/admission.py) 并核对原补丁。两个父本分别取自 `.agents/tmp/p4-game-walkjoin/merge-6uaqzqcb/Walk/Project` 和 `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`。唯一差异为 `Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs` 读完回响记录后重新构造投影市场；文件从 [f13e6b48…](before.sha256) 变为 [d56f71a0…](delta.sha256)。两份副本间仍只有 [25 项单机入口差异](../../solo/Win15Walk/delta.sha256)。各自从修正副本移除该行，全量复制到同层 `rollback/Project`，复核原件、候选及回退三棵树。

- [编译](groups.json)：两个候选分别 1 + 376 + 49 + 10 = 436 源，四个程序集均成功，各有四条既有 CS0169。
- [读取冒烟](Read.cs)：用 P16 `RaidProfiles` 构造两职业 C 预设，模拟主线 14 胜、回响 0–6 胜。各[回退本](rollback.csv) 0–2 胜读取正常，3–6 胜共 8 例均报市场轮次异常；各[修正本](fixed.csv) 14/14 读取并逐字节重打包成功。两入口和修正前后同组 14 个构筑摘要一致。4 胜时完整角色市场轮次 6、投影为 1；6 胜时投影为 2。原始角色序列化结果不变，投影无市场库存、邮件、订单；完整角色错误轮次、成功样本附带尾字节仍被拒绝。
- [20 项本地输出指纹](outputs.sha256) 相对于本次输出根。两本的组表和两份 CSV 分别逐字节一致，各归档一份；编译日志含当次路径。脚本与证据见 [evidence.sha256](evidence.sha256)。

从工程根执行首行即可复建、回退、联编、比较并复核。后两行分别复验现有副本或单独复建两份回退树，均另建新目录。需原冻结父本、Python 3.13、既有 Win15Ready / J16 编译引用和 V13 的 .NET 8 环境。

```powershell
python -B -X utf8 .agents/plans/p4/game/EchoJoin/merge.py
python -B -X utf8 .agents/plans/p4/game/EchoJoin/merge.py --check .agents/tmp/p4-game-echojoin/merge-w5n0bz4i
python -B -X utf8 .agents/plans/p4/game/EchoJoin/merge.py --undo .agents/tmp/p4-game-echojoin/merge-w5n0bz4i
```

本项只覆盖托管编译和内存投影，完整流程与双席另验。未启动 Unity、Player，未访问真实存档或改写上游。本页兼独占区交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
