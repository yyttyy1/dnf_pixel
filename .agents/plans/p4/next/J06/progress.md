# J06 · v0.71 工程核验｜2026-12-26 上海

**已交核验，未放行构建。** 冻结包的两项战役导出、旧配置、五场景引用及表账核对通过。静态发现 3 处编译风险、12 个新页缺父调用、6 个 HUD 缺调用。只在 `D:/dnf/.agents/plans/p4/next/J06/` 写入，未改工程、开 Unity、运行 Player、碰真实档或提交。主会话按 J07 新指纹复验。

## 复跑与证据

从工程根执行（Python 3、Node、PowerShell 7 附带 Roslyn）。[原始检查](audit.txt)记录每个方法定义、来向行号、事件与最短静态路径；[字段差分](copy.csv)与[隔离重导](copy-check.txt)独立于基线。

```powershell
python -B .agents/plans/p4/next/J06/check.py
python -B .agents/plans/p4/next/J06/preview.py
python -B .agents/plans/p4/next/J06/check.py --candidate '<J07 独占工程副本绝对路径>' --strict
```

- 输入 `.agents/tmp/p4-baseline-1226/source.zip`，`sources.sha256` 指纹 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8`，逐文件核对 2,562/2,562。五工程目录 1,747 项另算 `bff300d47ef016f69b0e80252dc9bad7b537302be0ef4fca7e613e54fa9f08cb`（相对路径用 `/`、按 Unicode 码位排序，UTF-8 每行 SHA256、两个空格、路径、LF）。候选参数拒绝实时根工程，只读独占副本，重算其工程指纹；每次在包内 `.tmp/` 隔离运行。
- `node Tools/export-campaign.mjs --verify` 和 `--tables --verify` 通过；旧 `node Tools/export-config.mjs --check` 通过。`preview.py` 已在另一临时副本按 ID 和字段核原值，试改 12 处、两项旧导出均正确拒绝、分别重导后再验通过；变化为 3 张战役表和 2 项输出，旧 `CombatConfig.json` 重建逐字节相同。没有将文案试改版认作 J07。
- 基线 `--strict` 实测退出 2：共 33 条复核提示＝7 个匹配旧措辞的字段＋1 个分部问题＋12 页＋2 个缺定义＋5 个未连辅助钩子＋6 个未连 HUD。按方法/字段计，**不是 33 个独立故障**。默认模式列提示，硬检查失败才返回非零。严格模式也报告计划后置的页，需按本版范围确认关闭或接通。Roslyn 只读 `M4Game` 语法树，按唯一方法名追内部直接调用、事件绑定和具名回调参数；不分析条件真假、界面命中、跨类动态派发或程序集语义，不代替 Unity 编译。

## 场景与模块

- `EditorBuildSettings.asset` 五个启用场景顺序及 GUID 已核。`BuildCampaign` 只打 `Campaign.unity`，脚本 `M4Game.cs`、`Campaign.json`，14 个外部引用均有唯一 meta 和文件；旧 `DuskTown / ProgressionLoop / CombatSlice / Main` 分别用 `M3TownGame / M2AdventureGame / CombatSliceGame / TrainingGame` 和 `CombatConfig.json`，各自 Build 脚本只选本场景。`DnfPixel.Campaign.autoReferenced=false` 且仅引用共享 `DnfPixel.Characters`。这能证明入口与表的静态隔离，不能证明旧包体完全不带全局 Resources。
- `Campaign.unity:159–166` 的 `bridgeOpen / clockStopped / clockRinging / innOpen / lamplighterRescued` 为旧序列化残留，`townBase / lampGateOn / lampsAllOn` 声明未消费。实际 `TownCanvas` 读 `Resources/TownV02`：8 图层、20 张角色图头尺寸与 2 通行图长度及出生/桥位抽样通过，`TownWalkV02` 与 `StreetMap` 的 9 坐标一致。勿按旧地标表坐标挪点。
- P4 的 `Runtime/*.cs` 与 `Assets/Campaign/Runtime/Features/<包>/` 逐字节对照 41/47 相同，含 `finale/FinaleStage.cs`。`hero/BattleHeroArt.cs`、`BattleHeroPose.cs` 及 `summon/FamiliarTrial.cs`、`SummonHud.cs` 不同，`hero/HeroMobilityArt.cs`、`mobility/MobilityHud.cs` 未在对应位置。结合 J05 按依赖合入，不能只拷其中一件。

## J07 接入顺序（下列源码相对 Assets/Campaign/Runtime）

1. 先解决 `Adventure/M4Game.cs:88` 的 `TickAtlas()` 缺定义，`Features/roster/RosterHud.cs:200,231`、`saves/SavesHud.cs:70` 的 `ReloadRoster()` 缺定义，`boss1/GateBellHud.cs:13` 的 `partial void ShowBoss1(BattleSimulation battle)` 缺声明（补同签名声明或改为普通成员）。换角成功再刷新本席、衣橱、委托和事件，避免沿用上席缓存。
2. 原 `CampaignHud.OnGUI → TownHud` 已有 1 装备 `Workshop → GearOverview`、2 制作 `CraftGuide`、3 技能 `Skills`、4 手记 `ShowJournal`、5 地图 `StreetMap`；设置、暂停、舟册练习也有调用。新增 `DrawGuide / Story / Residents / Codex / Bounty / Forge / Roster / Saves / Wardrobe / Sword / Summon / Lobby` 均为独立 `Draw*(Rect)` 定义。父级需提供入口、冻结、返回及 900×450 分组；旧手记不是镇志，旧制作不是新工坊。`ResidentStreet.Draw` 前后景已入 `TownCanvas:105,117`，`ResidentClick` 仍需在自由走动页控件后转居民页。`InitWardrobe`、`RosterSavePath`、`ObserveBounty` 已接；`ChangeOutfit` 仅临时改镇内显示，需导向持久衣橱。剑术、召唤、大厅开放时分别接 `TickSword / TickSummon / TickLobby`；`DrawLobby` 内已有 `LobbyFight` 回调，`CloseLobby` 已入销毁。试玩/练习不等于职业存档或正式联机。
3. `FightHud` 非试炼分支调 `ShowBoss1…4`；`CombatSliceView.Draw` 已有三地场景提示、角色、敌人与特效，不等于四个 HUD 已显示。`ObserveReport / TickReport` 已接，`DrawReport` 需覆盖战斗与失败两路（`OnGUI:65` 已先转 `ResultMenu` 返回）。`DrawFinaleStage` 已入 `DrawStage`；`DrawFinaleHud` 要覆盖 `TrialFightHud` 和试炼胜利确认。`Campaign.cs:109` 将“额外技能槽待审”替为“仅可用普攻、追斩、破势、回风守和跳跃”。

## 四章与文字

`Config/Campaign/WorldInteractables.csv:5` 的 `storage.prompt` 经 `CampaignTown.SitePrompt → CampaignHud:143` 可见，“四槽”确实会露出；同一行 `description` 又写“四槽、双预设、不扩展十二槽”，仓库打开直接进 tab 1，未见该段直显。实际 `EquipmentSlots` 为 12；`ProgressionService:557–562` 建 A/B，`ChapterSession:37 → LegacyBridge:21–22` 补 C，`GearOverview:437–446` 按真实数组绘制。只改战役表，不改旧场景表。道场仍写“三层试炼”，桥路“前两场”会误导；实际跳 `C1-02/03`，仍须勘察与简报。普通/桥/钟为 16/14/14 战，均 36 必需权益、76,433 XP，勘察 4 笔补经验不记实战。

| 章节 | 当前首领路牌欠缺；读招依据 | 隐藏与交付 |
|---|---|---|
| 暮铃山道 1–10 | `Hints:5` 仅讲撞墙/破势。`GateBellFight:14,83–88` 撞悬铃倒地 2.1 秒、事件 Interrupted；修钟每场可主动打断一次 | `ChapterSession:94–95` 仅 `WallStunned + gate_wall_charge` 触发救援。普通过关镇口亮，救援全街亮 |
| 回声铜矿 10–35 | `Hints:13` 仅讲护卫。`MineEncounter:96` 砸栓 2.5 秒；热轨换轨保命，跳或正面精挡反震 2.22 秒 | `C2-03` 交付后才有 `C2-H1` 第七班 |
| 逆潮裂谷 35–65 | `Hints:20` 未讲潮印。`RiftBattle:21` 反噬 2.35 秒；盖住司闸、锁红再撤，干岸仍需躲扑 | `C3-03` 交舟册只露船号，`C3-04` 重开水路才有 `C3-H1` 迟归渡口 |
| 月痕深庭 65–90 | `Hints:27` 未讲回刻。`CourtEncounter:128` 撤离旧圈后穿亮口站青盘开核 2.65 秒 | `C4-03` 交付后 `C4-H1` 无名星位；终局需 90、`clear:C4-04`、`c4_c04_boss`、`c4_q05_close`，六拍与表一致 |

`Campaign.cs:117,305` 路牌读 Hint；交付用 `VisibleReturn`，首章钟路和补打另有提示。`ChapterGraph:154–166` 先查交付再列隐藏；后三章可从菜单调查，未见夜班灯、夜航灯、井面补星专属街景层，后交 J09。上述为源码与表核对，专招目视、改键、真实进退、写锁后重试、重启及旧场景实机回归待验。

**回退**：本包仅检查，无需还原根工程。合流方若采纳文案，在同一隔离副本只回退 `copy.csv` 中确实采纳且仍等于 after 的单元格，再运行 `node Tools/export-campaign.mjs` 与 `node Tools/export-campaign.mjs --tables`，重验两个目标及旧配置。接线按 J07 分步差分退至上一指纹，勿整包覆盖后续变更。基线 Git `master@0ae590c`，工作树已有未提交内容，精确输入以上述 ZIP 为准。token 用量或压缩阈值不可读取，无法精确判断 90%。
