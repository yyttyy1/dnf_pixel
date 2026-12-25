# M4 任务与奖励候选

在工程根目录用 Python 3.10+ 和与 `data-bridge` 相同的 Node 环境运行：

```powershell
python -B .agents/plans/m4/quest-tables/check.py --write
python -B .agents/plans/m4/quest-tables/check.py
python -B .agents/plans/m4/quest-tables/check.py --strict
```

首条仅刷新本目录的四张 CSV、[QuestCatalog.json](QuestCatalog.json)、[规则报告](report.json) 和 [完整内容报告](content-report.json)。第二条对四表与 JSON 重建比对；第三条同时返回完整内容检查退出码。三条都在本包的临时树将四表叠加到 `../data-bridge/candidate/`，执行副本完整导表及原 `../data-bridge/audit.mjs <副本> --strict`，使用正式角色帧，保留原始、适配后两套诊断。任一上游表与候选不符、重复提供新表、产物漂移、任务引用失败或物品来源变化均阻断。`--write` 是再生成操作，不用作发布门禁。

## 领取契约

- [Quest](Config/Quest.csv) 和 [Reward](Config/Reward.csv) 严格沿用 `content-node/tables.mjs` 的列。`quest_<RewardId>` 和 `xp_<RewardId>` 稳定标识任务及明细，二者通过 `RewardId` 连接 `Planning/ExperienceLedger.csv`。来源逐行比对 `chapter-encounters/chapter1-experience-ledger.csv` 和 `regions/experience-ledger.csv`。每章 4 战斗、5 主线交互、1 隐藏，均为一次性。`ResultFlag=claimedRewards:<RewardId>` 表示 `profile.claimedRewards.Contains(RewardId)` 的只读投影，不新增档案字段，也不证明确有过战斗或交互。经验金额只取台账 `XP` 的投影，不能再加一次台账或楼层 XP。
- `EntryId` 指向真实 `WorldInteractable.Id`。`gate` 是地区路线总入口，`notice_board` 是首章镇内交付入口，`workshop` 对应铜料回镇；这三个已有面板的 M4 导航和确认操作是候选接线。`cracked_wall` 只提供线索。不能点击面板就领钱或把 `gate` 当全部任务的完成条件。
- [QuestSource](Planning/QuestSource.csv) 的 `(Route,RewardId)` 是领取来源键，`QuestId` 外键指任务；按 `(Route,NodeId,Trigger)` 找到本次意图对应的集合。`EntryId` 为实际来源面板，勘察可替代原公告栏交付。`NodeId` 关联 `EncounterC1` 或 `Node`，`AreaId` 是内容所在区，`WorldRouteId` 指旧世界路线，`Step` 指首章九步。`AfterRewardId` 仅为紧邻前置；完整资格必须在事务克隆档按 `settlement.CheckAccess` 与 `chapter-route/ChapterGraph.Read` 校验已提交前缀、`chapter:C1:active`、等级、路线和真实战斗。禁止由客户端提交奖励键或数额。
- [QuestCatalog.json](QuestCatalog.json) 是四表的独立投影，数组 `quests/rewards/questSources/legacyCredits`，字段首字母小写；`quantity/step/historicalXP/missingKeyXP` 为整数，无步骤时 `step=0`。原导表器不会把这四张表写入 `CombatConfig`。正式接入应在单一导表入口追加上述投影及来源检查，复用宿主现有结算事务。

## 防止重复支付

1. `Fight` 必须收到对应房间 `RoomCleared`。`FirstClearNodeId` 与 `RewardId` 联查 `Config/FirstClear.csv` 的 16 份实战包；首次 `world.worldFlags:clear:<节点>` 才能发保底及可选抽选，图纸由此事实和 `Blueprints` 派生。材料与装备不再抄入 Reward；旧层保底不叠加。后三区 `RegionalClaims` 禁止非零抽选池。
2. 桥、钟共享标准线前两步，须已修复对应设施并开通路线。`claim:route_survey` 一次处理同路线四行 `Survey`，仅补缺键，0–690 XP，空 `NodeId` 表示没有实际走过节点。补打标准线仍可首发物品。出发委托独立；三线 `C1-H1` 只认 `C1-04` 二阶段 `WallStunned:gate_wall_charge`，与首领通关分开。
3. `Route` 在后三区选择前为地区 ID，选择及之后为 `Cn-A/B`。`Choose` 同笔提交共享 q03 和唯一 `choice:<节点>`；`Deliver/Choose/Resolve` 要求 `ChapterRoute.OnInteraction` 的真实确认。C2、C4 隐藏在 03 交付后，C3 在 04 交付后。试炼需真实 `C4-04`、结章、Lv.90，不新增奖励。
4. [LegacyCredit](Planning/LegacyCredit.csv) 对照 `integration/LegacyBridge.cs`。旧凭据存在且新键未领才补 `MissingKeyXP`；即使 0 也记新键。旧楼层仅恢复相应 `clear:`，不再发物资。新旧同键不得再加差额。
