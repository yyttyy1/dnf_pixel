# TwinSword · 双职单机版默认剑士普通线

2026-12-27 22:35 上海，`D:/dnf`，核查时 `master@67a638d0`。两份空目录实跑均通过：**默认剑士 1 级起步，主线 16 战、36 笔，50 级单席六阶段首胜，返镇重开，重读尾页，再战返镇再重开**。初始短剑到底，不换装、不做支线、不预填进度，四章至首胜没有中途重开。未发现本路线产品断链，无产品差分。

唯一受测源码 `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`，每次运行前后核对 [Win15Walk 清单](../Win15Walk/candidate.sha256) `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f`，2,065 件，检查内容、缺失和额外文件。证据取自 `.agents/tmp/p4-twinsword/run-kclz_3br/`，独立复跑 `run-gf2_3xvp/`。两次各 36,674 帧，18 战全胜，46 处核对当前角色有效档与内存编码；两次均无待结算、组队、远征权益或 System.Net 事件。

| [存档序号](journey.csv) | 实际落点 | 累计经验 / 主线笔数 |
|---|---|---|
| 1 | 合成 `mock/DuskBell/TwinJourney15/CampaignProfile`，唯一原始槽位，1 级，0 金，`worn_sword` | 0 / 0 |
| 10 | 首章普通山道，未修桥或钟，10 级 | 1,880 / 9 |
| 19 | 高坡风井，20 级 | 17,043 / 18 |
| 28 | 东泄口，35 级 | 44,236 / 27 |
| 37 | 晨星台，50 级，完成最后交付才开放终局 | 76,433 / 36 |
| 38–39 | 南门标路、步行南街阵、候钟埠正北双钟院；首胜待确认，存档与 37 完全相同 | 76,433 / 36 |
| 40–46 | 确认后返暮铃镇「尾声 · 留门」；重开、重读、再战、返镇又重开。七次主档 SHA-256 一致，唯一结局标记，840 金 | 76,433 / 36 |

运行 `python -B -X utf8 .agents/plans/p4/solo/TwinSword/run.py`，使用本机 .NET 8 SDK、`D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine` 下的托管引用。只启动编译器和 .NET 探针。每次新建独立 `run-*`，输出目录、临时目录及合成用户目录均在本任务区。退出码 0 且末行 `PASS candidate unchanged, 46 checkpoints and playback match` 为准；新档有独立盐，跨档比较全部可见列和摘要变化次序，不要求不同角色的原始档字节相同。

[run.py](run.py) 与 [Tour.cs](Tour.cs) 复用 [Sword](../Sword/Tour.cs) 结构、J25 Replay 键沿与主线选键、P13 RaidPilot 终局选键。候选 376 件运行时代码及 HeroIdle 参与编译，五件在临时目录接入无画面宿主：M4Game 取实际启动存档步骤和 Update 调度，QuayHud 改读原门牌与通行图，TownAtlas、MenuKeys 和 UnityKeyboardAdapter 用空输入法、无鼠标与托管按键。名册、成长、移动、战斗、终局及确认由候选逻辑处理；只向输入层送方向和按键。每次重开重建配置、宿主、名册和活动档。调试中再战空槽的 `null` 与空串曾被旧断言判异，按 `TrialGate.EquippedItem` 的空槽语义修正探针，仍逐槽核实例并要求只装备初始剑。

[输入](ticks.csv) 为 120 Hz 连续段，x/y 右下为正；[房间](rooms.csv) 末两战各 1,675 tick、余 66 HP，末两行 `phase2` 值 63 表示六阶段齐全；[事件](events.csv) 的 frame 为全局帧、tick 为当前或最近一战时钟。[结果](result.txt) 与 [证据清单](evidence.sha256) 可复核。范围为托管离线输入，未启动 Unity 或 Player、未操作真实档，未评价画面与真人手感。本页兼任务交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
