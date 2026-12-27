# 双职单机 · 女召唤连续实跑与回响入山修正

2026-12-27 22:45 上海，`D:/dnf`，核验时 `master@67a638d096`。**原候选桥、钟均能直通终局；先完成四回响则两路都会卡在山门。** [一行差分](admission.patch)已在独占临时副本验证，两路四回响后均能击败抹平者、返镇、重开并重读尾声，未接入上游。只读 `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`，按 [Win15Walk 清单](../Win15Walk/candidate.sha256) 运行前后逐件核对 2,065 项，清单 `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f`。

| [六组独立新档](evidence/summary.csv) | 桥 BBB / 钟 ABA 战斗拍数 | 结果 |
|---|---:|---|
| 原候选直通 | 10,122 / 10,789 | [桥](evidence/direct/bridge/output.txt)、[钟](evidence/direct/clock/output.txt)各 14 主线 + 1 终局，独立进程重开通过。 |
| 原候选四回响 | 16,556 / 17,223 | [桥](evidence/repro/bridge/output.txt)、[钟](evidence/repro/clock/output.txt)均走到双钟院，Z 确认后报「山门未开放，请核对主线交付。」实际 `Ready=True`、活动数 0，未改档。`REPRO` 表示故障复现。 |
| 修正后四回响 | 17,673 / 18,340 | [桥](evidence/fixed/bridge/output.txt)、[钟](evidence/fixed/clock/output.txt)各 14 主线 + 4 回响 + 1 终局，独立进程重开通过。 |

**原因与接入。** `RaidBuildWire` 不传市场或主线遭遇次数，但传 `echo.Wins`。`Read` 建临时角色后用 `Pack` 复核规范字节，市场校验要求 `Round = (encounterCounter + echo.Wins) / 3` 取整。临时角色主线计数 0、市场初值 0，第 3 胜起不匹配。实测[原版](evidence/repro/bridge/projection.csv)与[修正后](evidence/fixed/bridge/projection.csv)逐胜 0–4 的构筑字节摘要完全一致；原版第 3、4 胜解码报「市场轮次、货架或订单数量异常」，修正后全部成功。`projectedRound` 列为投影所需轮次；4 回响时完整档为 6，投影为 1。

唯一改动为 `Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs` 读完回响记录后 `p.market = MarketBook.Start(p);`，仅按投影字段初始化空市场。保留原始角色、协议格式、完整档与构筑校验。[admission.py](admission.py) 的 `adapt(raw)` 校验原字节 `f13e6b485af8396f72f57ba9f96cffd98b5c982103266a510c81cf8b6e578539`，核对删去新增行可逐字节回原；[新摘要](delta.sha256) `d56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19`。合流仅取此行。脚本与证据不入产品。

**实测链条。** 各组从空的 `mock/DuskBell/TwinJourney15/CampaignProfile` 新建默认剑士，走 `CharacterRoster.CreateCampaign` 创建「铃枝」。全程同一个角色、进程与 `Campaign`，1 级 0 XP、0 权益、练习短杖起步，无预填、移档或续跑。城镇方向键与 Z，经实际 `WorldDriver` 行走、选路、修地标、勘察、过白石、交付和传送；[桥](evidence/fixed/bridge/journey.csv)、[钟](evidence/fixed/clock/journey.csv)章末 10/20/35/50 级，1,880/17,043/44,236/76,433 XP，2/6/10/14 战，9/18/27/36 权益。山道两项勘察无虚记战斗。两路主线分别 239/240 手令、78/76 伙伴命中；钟路首章首领敲铃 1 次。四项自选技能全部主线实放。背包装备和技能用游戏服务；制作腰带、戒指，穿戴衣、杖和两件饰品。回响组四场全反制、两图样双反面、余 0 片。

[桥](evidence/fixed/bridge/phases.csv)、[钟](evidence/fixed/clock/phases.csv)终局均 1,117 拍、6 阶段、4 节拍、1 打断、2 换位、77 核伤；各 18 手令，第 472 拍伙伴命中 23。未确认时与入场摘要相同，Z 后只有一条结局，南门 `dusk_town (720,728)`，重开重读摘要不变。修正组每路 58 次女召唤落盘比对，[桥](evidence/fixed/bridge/owners.csv)、[钟](evidence/fixed/clock/owners.csv)各 59 次默认剑士检查（含创建前）。六组 330 次默认档检查，摘要、写入时间、备份与 1 级剑士数据均未变；10 个托管进程监听 System.Net 事件均为 0。

**复跑。** 根目录执行，需 Python、.NET 8 和 Win15Walk 本地托管引用。复用 Win15Ready/V13 的编译入口、J25 战斗断言与 Pilot、EchoPilot、P13 RaidPilot 和 [Summon](../Summon/Summon.cs)。[宿主](Host.cs)替代场景和物理键态，以地图路径指导方向，战斗走 `InputRouter → CampaignControls.Frame` 120 Hz；重用仅改类名的 `Homecoming.cs`。建角与装备调用实际服务，不证明 GUI、真人、Unity、Player 或联网行为。未访问真档、成品或改写 Git。

```powershell
python -B -X utf8 .agents/plans/p4/solo/TwinSummon/run.py
python -B -X utf8 .agents/plans/p4/solo/TwinSummon/archive.py --check replay-06mqcol1
python -B -X utf8 .agents/plans/p4/solo/TwinSummon/archive.py
```

第二行换成首行打印的新 `replay-*` 名称；本轮原始记录 `.agents/tmp/p4-twinsummon/replay-06mqcol1/`，[原始摘要](evidence/raw.sha256)相对于其上一级。第三行只核 [64 项证据和脚本](evidence.sha256)，清单 `d1ba5fa4d90799cfda0629ba323d38561307940a94c54a035238618a9083d86d`。归档保留各组档案、行走、入场与重启证据；主线表和战斗房记录经三组比对后只留修正组全表。此页兼独占区交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
