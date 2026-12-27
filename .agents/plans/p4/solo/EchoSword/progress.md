# EchoSword · 默认剑士回响后山门对照

2026-12-27 23:07 上海，`D:/dnf`，`master@67a638d0`。**原版 3、4 次回响胜利后卡山门，重启进程仍复现；只应用 [TwinSummon 的一行修正](../TwinSummon/admission.py) 后，0、2、3、4 胜均首通、返镇、冷重开、重读尾页、再战、返镇并再次读档。** 无需另加剑士差分。只在独立副本验证，未接入候选或上游。

| [实测分组](summary.csv) | 原候选两次确认 | 修正副本两次确认 | 两版实档 / 临时构筑所需市场轮次 | 保留金币 |
|---|---|---|---|---:|
| 0 胜 | 首胜、再战 | 首胜、再战 | 5 / 0 | 840 |
| 2 胜 | 首胜、再战 | 首胜、再战 | 6 / 0 | 920 |
| 3 胜 | 拒绝、重启后再拒绝 | 首胜、再战 | 6 / 1 | 960 |
| 4 胜 | 拒绝、重启后再拒绝 | 首胜、再战 | 6 / 1 | 1,000 |

8 份独立空档、16 个托管进程。[山门记录](doors.csv)中首轮和冷重开各一次，16 次均 `Ready=True`。原版四次拒绝均显示「山门未开放，请核对主线交付。」，活动数为 0，未写结局；[构筑读回](projection.csv)与准入诊断均报「市场轮次、货架或订单数量异常」。主线遭遇次数 16 不传入临时构筑，`echo.Wins` 会传入，因此第 3 胜开始临时市场需要从 0 变为 1。[修正](../TwinSummon/admission.patch)仅在读出回响字段后以 `MarketBook.Start(p)` 初始化临时市场。34 次构筑检查中，同一胜数跨版本、跨进程的构筑字节摘要一致；成功解码时验证可原样编码且临时货架、订单、邮件均为空。

每组从默认剑士 1 级、破旧短剑出发，实际键入普通线 AAA 至四章 16 战、36 笔、50 级、76,433 XP；再依次走回响山道、矿、裂谷、深庭直到指定胜数，保留全部碎片，不换装、不兑换、不预填或复制进度。回镇经南门标路到候钟埠，步行至双钟院两次 Z。原版及修正每组首轮直到实际确认山门的输入完全一致；0、2 胜首轮及再战完整输入、战斗和事件表也完全一致。[12 场终局](rooms.csv)均单席六阶段、1,675 tick、余 66 HP，首胜确认才写入「尾声 · 留门」。[检查点](journey.csv)自四章交付起，`profileDigestGroup` 为每个空档内按主档 SHA-256 首次出现顺序分组；冷重开至再战重读结束全程与首轮最终摘要一致，结局标记始终一个。拒绝组重开只重试入场，不计再战。所有进程 [System.Net 事件为零](results.txt)。

从 [Win15Walk 清单](../Win15Walk/candidate.sha256)只读 `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`，原件与两副本各核对 2,065 件。原清单 `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f`，修正副本清单 `986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4`，唯一不同文件 `Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs` 为 `d56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19`。复用冻结的 [TwinSword](../TwinSword/progress.md) 键盘、宿主和战斗断言、J25 EchoPilot；[补充驱动](Echo.cs)运行于临时树外的测试程序。上述账本、山门及结局经候选业务逻辑处理，仅无画面托管验证，不涵盖 Unity、Player、真人或真实档案。

项目根运行以下命令，第二行换成第一行输出的 `pair-*` 名。依赖同 TwinSword 的 Python、.NET 8 及本地托管引用。`REPRO` 是原版预期故障，整组以前后清单与 8 组比对均通过为准。

```powershell
python -B -X utf8 .agents/plans/p4/solo/EchoSword/run.py
python -B -X utf8 .agents/plans/p4/solo/EchoSword/review.py pair-060ftw_e
```

[原始 115 项索引](raw.sha256)相对 `.agents/tmp/p4-echosword/pair-060ftw_e/`，包含各进程的输入、战斗、事件、落盘、构筑及山门证据；[归档清单](evidence.sha256)相对本目录。[比对脚本](review.py)在新运行中核五张留样表，跨档随机盐只按摘要变化次序比较。本页兼独占区交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
