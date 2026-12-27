# EchoWire · 回响入场与双席读取

2026-12-27，`D:/dnf`。**两职业同一批 20 份合法构筑，原读端从第 3 胜起误拒 14 份，修补后 20 份全部通过。** 逐份打包摘要相同，构筑格式 1、上限 10,000、房间版本 `1.3-party-1` 均保持。旧读端仍会拒绝达到门槛的包；对局两端都需要更新读端。

仅在独立副本复用 [TwinSummon 原修补](../../solo/TwinSummon/admission.patch)。远征 `RaidBuildLock` 和双影对方外观都经过 `RaidBuildWire.Read`。原角色市场轮次是 `(章节胜场 + 回响胜场) / 3` 的整数商；构筑包省略章节计数和市场账本，临时读取时只能按回响胜场计算。原读端沿用空账本的第 0 轮，重新打包校验时误报市场异常。修补在读完 `echo.Bought` 后只重建临时账本。

- [原读端](evidence/original.csv) / [修补读端](evidence/fixed.csv)：剑士与召唤师各测 0–7、9 和 `Int64.MaxValue` 胜。含 4 胜兑换并翻转两件装备、9 胜 7 张全收集。合法包通过后重打包一致，指纹、技能与职业约束仍由正式规则处理。每次读前后比较角色编码；去掉账本、金币与章节计数不改变包。
- [异常拒绝](evidence/denied.csv)：14 个协议或包体反例、5 个来源角色反例，包括缺失与多余字段、错误收支、未知或重复图样、错轮、计数溢出、缺第四章收尾、未结算。连续拒绝后能用原席位正常入场；第二席拒绝同一身份，封席后拒绝换包和错席指纹，原席可续接。
- [普通远征](evidence/default-raid.txt) 和 [回响双席远征](evidence/rounds-raid.csv)：沿用 Join15 的 P19 断线流程。两剑士、混编、两召唤师各交换房主，6 组均完成一败、一胜、3 次重连、一次返城；各席各一次首胜。双方均核对对端包重新编码及市场隔离。
- [普通大厅](evidence/default-lobby.txt) 和 [回响大厅](evidence/rounds-lobby.txt) 各 11 项，与 [Join15 基准](../Join15/Mirror/checks.txt) 日志摘要相同。覆盖双影外观、混房拒绝、掉线重试、领取恢复和离队；双影默认开关仍关闭，只在录制器中启用。 [双席指令](evidence/orders.txt) 25 行与 [Party](../Party/orders.txt)、[Extend15](../Extend15/Summit/orders.txt) 逐字节相同，每职业 229 种布局 × 8 种按键组合。
- [回读 34 份合成档](evidence/saved.csv)：7 次章节胜利，3/6 次回响胜利。角色自身轮次保持 3/4、库存 1、修订号 73；对端临时轮次 1/2、无库存、无修订记录、无章节胜场。

复验：工程根执行 `python -B -X utf8 .agents/plans/p4/game/EchoWire/replay.py`，由 [脚本](replay.py) 和 [托管探针](Probe.cs) 在 `.agents/tmp/p4-game-echowire/qa-*/` 新建副本。此轮 `qa-7f8j15q7` 分步执行回环、读端对照与磁盘复核，证据见 [清单](evidence.sha256)。远征矩阵末尾的帧序号会随本机调度变化，以断言和结果列为准。

[WalkJoin](../WalkJoin/candidate.sha256) 只读源 `.agents/tmp/p4-game-walkjoin/merge-6uaqzqcb/Walk/Project` 2,065 项，运行前后均匹配 `7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7`。仅 [原差分](../../solo/TwinSummon/delta.sha256) 一项，副本排序清单 `d0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501`。只用 .NET 8 托管运行、合成档及 `127.0.0.1` 临时端口；Unity、Player、跨设备、正式联机和真人未验。无真实档或上游修改。

本页兼任务交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
