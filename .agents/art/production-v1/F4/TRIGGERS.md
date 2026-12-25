# F4 · 界面反馈触发表

依据 `Assets/Scripts/` 的服务返回值，不解析中文文案。下表是主会话后续接入建议，当前未改代码。`Adventure/M2AdventureHud.cs` 的装备、配方、战斗结算及 `Adventure/M3TownHud.cs` 的工坊、仓库、旅馆、战斗是展示位置。`M2AdventureGame.cs` / `M3TownGame.cs` 多处只保存 Message，需在调用点保留一次本次结果、前后快照，不能在 OnGUI 中按消息重播。结算建议在 `Progression/AdventureSession.cs` 的 `FinishReward` 交付一次，`Enter`、`RetryRoom`、读档、关闭、离开、切房时清未播队列，不读取残留 LastReward 再发。动画均不阻塞输入，不改变提交或战斗时钟。

|资源 / 时长|一次性触发与位置|静默或替代|
|---|---|---|
|`first_clear` 900 ms|`ProgressionService.GrantRoomClear` 成功、`Reward != null`，`claimedRewards` 本次新增 `floor:{layer}`。在结算铃扣外侧展开。|进房不播；重打 `AlreadyClaimed`、`DuplicateRequest` 只提示。`InventoryFull` / `SaveFailed` 阻断，保留原 `RetryReward`，仅实际成功时播一次。路线完成另算。|
|`acquire` 650 ms|同次已提交 Reward 中**实际**材料、装备，按展示行逐个亮框；共用一件，数量另绘。|不为候选、经验或已拥有库存亮框；不做地面物、按键、飞入背包或二次领取。|
|`level_up` 900 ms|本次结算 `Reward.levelAfter > levelBefore`，等级文字左侧独占空位。多级合一次，显示前后值。|无等级变化、旧档进入静默。|
|`equip` 500 ms|`Equip` / `Unequip` / `SwitchPreset` 返回 Ok 后比较武器、上衣、鞋、饰品的实例 ID。只在发生变化的槽合扣，卸装用 I1 空槽底。|相同槽值或重选同一预设不闪；A、B 不同但装备完全相同，只变选中态。|
|`craft` 700 ms|`Craft` 的 Ok 且 Item 非空，产物槽下沿起火星。|单次图纸制作完不可重复；不自动换装。不足见 denied。|
|`enhance_ok` 800 ms|`Enhance` 的 `Ok && Code == Ok && EnhancementSucceeded`，武器框顶聚晶，显示提交后的强化值。|+3 不继续，材料不足不播。|
|`enhance_miss` 650 ms|`Ok && Code == EnhancementFailed && !EnhancementSucceeded`，框外落灰，提示仅消耗本次材料。|这是已提交失败，装备不碎、不降级；**不可仅看 Ok 播成功**，也不把它的 Reward.materials 消耗文字误作掉落。|
|`rest` 1050 ms|`World/WorldService.RestAtInn` 返回 `WorldCode.Ok`，在明确休整结果旁升汽，显示下次战斗满生命、MP。再次休整若新请求成功同样播放。|`town.inn=open`、`town.rested.full` 是持久状态，不用读档、路过、设施已开推断新休整；不虚构战斗中持续回血。|
|`denied` 450 ms|真实请求被拒，如材料不足、等级不足、槽不符、背包满或写盘失败；仅有对应对象时用暖色括号，旁边保留原原因。|纯按钮禁用、重复、已领取、已制作不动。无目标框时仅用原提示和重试。|

## 配置对照

- `DropTable.csv` 16 行全为首通。1 层 60 经验、矿 3、绳 1，加短刃/轻履/巡山护符 60/25/15 权重三选一。2 层 90 经验、木 2，加短衣/逐风战靴/回响佩饰 35/35/30。3 层 120 经验、残片 1，加守势徽记/灰铸胸甲/残片 40/45/15。残片也可重复出现，按真实清单展示，不保底额外装备。
- `Recipe.csv` 单次零金币：暮铁长剑 2 矿 1 木（Lv.3 配方）、灰铸胸甲 3 矿 2 木（Lv.5 配方，物品本身 Lv.3）、逐风战靴 1 矿 2 木（无配方旗标，但产物要求 Lv.2）。另检查背包容量 20。`Enhancement.csv` 仅武器，+0→1 为 1 矿 1 木必成，+1→2 为 2 矿 1 木 75%，+2→3 为 1 残片 2 矿 50%，零金币。规则存在不代表当前档资源一定可达。
- `CharacterProgression.csv` 新档首次依次通过三层刚好升至 Lv.2/3/4；解锁以实际结果为准。默认 `ProfileModels.cs` seed=20261224、计数 0、`DungeonRoom.csv` 首层盐 101，房间偏移 7919，按 `DeterministicRng.cs` 算得 72.3713/100，首层试排用轻履。`RewardSummary` 当前为展示名和材料文字，装备 ID 应从提交结果或库存差量保留，不重新抽签，检查脚本仅核算示例。
