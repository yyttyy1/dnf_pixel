# J25 · 双职业四章与单人终局 · 2026-12-26 上海

**开发候选已锁版，交龙核验。** `D:/dnf`，`T=.agents/tmp/p4-j25/`，工程 `T/Project/`；`T/candidate.sha256` 与[回放输入](Replay/evidence/source.sha256)均为五目录 1,998 项，清单 SHA-256 **`5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`**。双职普通、桥、钟六路均从空合成档至 50 级；单人抹平者六阶段另以合成前置档验证，两职首胜与再战均通过。`master@0ae590c`，未提交；根工程、J23 与玩家档未改，未启 Unity 或 Player。

## 合流与复现

从 J23 终版 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 复制 Assets、Config、Packages、ProjectSettings、Tools。按 [J25.patch](J25.patch) → Skills → Trial → Echo → Guide 应用[五个补丁](patches.sha256)。[差分](changes.sha256) 42 改、4 增、无删除；新增 TrialCaster、JourneyTips 及各自 `.meta`。`0f762ece…` 仅预演；`05179cfd…` 是组装版，终版另改 `TrialCueHud.cs`，专用召唤栏只取当前试炼，禁读普通战斗三槽。两版旧成绩不充作终版验收。

工程根执行 `python -B -X utf8 .agents/plans/p4/next/J25/merge.py verify` 可只读核对原件、压缩包、候选、补丁、差分、628 个唯一 GUID 和 14 个场景引用。换 `reproduce` 在新副本先正贴再逆贴；`seats`、`extras` 分别在新目录复测换席和教学、四招、回响。依赖 J23 原件、J16 离线编译工具、J07 Windows64 引用、G08 夹具工具、Python 3.12+、Git、Node、.NET 8 和本机 Unity 2022.3.62f3 编译组件。不要在锁版目录再次装配。

- 已回读 `T/rebuild-g8lf3w52-check/rebuilt.sha256`，正贴 1,998 项逐字节等于候选清单；`T/rebuild-g8lf3w52` 逆贴后的五目录实算与 `T/source.sha256` 1,994 项完全一致。复现脚本在写正贴清单前依次通过战役 JSON、C# 表 `--verify`、旧表 `--check` 和 166 源离线联编。两份编译日志只见 `M4Game` 三项既有 CS0169。收尾复核沿用完整复现产物，未重复装配。
- 回退仅在新空副本解开 `T/rollback-j23.zip`（`5f23f77c654bb45bcec136c07463a4ebb83d93897577976c78e412a70d941f33`），按 `T/source.sha256` 逐项核验；配原独立档。勿将已取得后章或回响权益的召唤档交给 J23。

## 同版验收

`Campaign.Command` 按本席三槽和实际按下、长按、方向调度；敲钟优先于护阵。主线与回响在成功入房后挂一次装备观察者，重试重建契约，离房清输入与目标。手击、指令与延迟招共用 `ApplySummonHit` 和战斗死亡凭据；矿盾预判不消耗，第四章破墙要手击、踩盘要本人。两职共用地区门槛，召唤仍为单人测试席，未开放双人大厅、剑技练习和衣橱。

- [Replay](Replay/progress.md) `p4-j25-replay/run-57pq4mkh`：物理键盘替身经实际路由，六路各 16/14/14 战，章末 10/20/35/50 级，每路 76,433 XP、36 项权益。共 88 场首胜、24 次败退重试、212 次重读、6 次末房写锁重试；六路均打断、换位、过墙、踩盘、开核并追击。召唤 46 次伙伴尾刀均唯一归属；落羽中退重入无旧目标。另进程重播 176,543 拍，7 份原始输出一致。此处只走到山门开放。
- [Trial](Trial/progress.md) `p4-j25-trial/run-x36jxyqp`：两职各验四项门槛，基础操作通六阶段，禁章节额外槽。剑士首胜/再战 2,111/2,072 拍，召唤 1,013/1,126 拍；锁写两次保留凭据，解锁只加一个结局标记，重载再战不重领。两轮 `result.csv` 与归档一致；未复跑另外两条补遗尾页。
- `T/joined-yhig0uvu/` 的 `source.sha256` 等于锁版。三包输入均含终版 `TrialCueHud.cs`。[Skills](Skills/progress.md) 277 项通过，齐驱、回哨、落羽、镇场 14/22/32/44 级门槛与四选三、重读、改键及六种取消均核对；主线钟路实际在 34 级才装落羽。[Guide](Guide/progress.md) 双职 8 组键位共 720 条，含逐章教学、图鉴和复盘。技能日志、教学表分别与 `Skills/checks.txt`、`Guide/lessons.tsv` 一致。[Echo](Echo/progress.md) 合成满级档双职各四门反制及一次无反制再战，707 断言、35,956 拍，两轮 6 份 CSV 均与组装版记录相同。上述为终版复测；各子包早期独立测试仍按原记录区分。
- [SeatCheck](SeatCheck.cs) `T/seats-a32ehiag`：两个合成满级席位五次启动，85 断言通过，含武器、F 槽和预设隔离，仅满级不能越过权益门槛，中退解约、护阵开核及伙伴不能代破墙。换席、教学、四招、回响、Trial、Replay 的 6 份输入清单各 169 项，已按候选及相应测试文件回读。
- [G09/J25](../G09/J25/progress.md) `p4-g09/full-6qbfkcac` 前后清单均等于候选，13 项运行记录与 10 项归档验签。双职三构筑三路线 18/18 经济实结、1,650 行相符，回响战斗模拟 270 场。主线逐拍实战范围以 Replay 六路为准。

[顶层 15 项交付清单](evidence.sha256) SHA-256 `49f64a9d6907e4cf2a4584e00c07ea440244b9cda210a4e079966b51c9409988`，覆盖顶层脚本、补丁、清单和五组子包说明与清单；子清单合计 48 项已逐项复核。J26 需在新合流版本上另跑四章、养成、剑士 72 路、城镇五门、换装及联机输入；本包未验实机画面、实体双机和真人体验。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本页交接。
