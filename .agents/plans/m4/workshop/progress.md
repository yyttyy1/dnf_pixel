# M4 工坊：隔离 C# 通过

2026-12-25，`D:\dnf`，`master`。仅在 `.agents/plans/m4/workshop/` 交付，未改正式工程、配置、UI、玩家档或 Git 状态。根目录复验（Git、Python 3.10+、PowerShell 7.1+）：

```powershell
python -B .agents/plans/m4/workshop/verify.py
```

实跑退出 0。`--keep` 可保留该次隔离树供逐行检查。`verify.py` 创建全新 `run-*`，用 `settlement/verify.py:stage` 复制正式规则、叠 `level-cap` 并复制既有 `ChapterClaims` 和 `LegacyBridge`；再叠 `slot-adapter`、`settlement`（保持槽位组的 `SaveCandidate`）、`save-v3` 与其测试差分。针对 `capacity-bridge.patch` 的三处重叠取默认容量常量和实例容量，保留扣料前检查；不合 UI。直接消费 `data-bridge/candidate/Assets/Data/CombatConfig.json`，另对照 `equipment` 原稿的首胜、升阶和预设，未生成另一套装备表。

两个差分按次序使用：

1. `schema.patch` 在 `CombatConfig` 增加 `firstClears: FirstClearDefinition[]`、`ascensions: AscensionDefinition[]`。供其他组共用，已合过则跳过。`grants` 和 `materialCosts` 均复用 `MaterialCostData[]`。
2. `workshop.patch` 依赖 `ItemInstance.rank`、`GameProfile.inventoryCapacity`、`ChapterActive` 和带锁的 `Commit`。`ProgressionCatalog.HasBlueprint` 先按 `firstClears.blueprints` 关联 `world.worldFlags` 的 `clear:<nodeId>`；等级配方仍查成长表和 `unlockedFeatures`，空图纸免查。`Craft` / `Enhance` / `Ascend(instanceId, stepId, requestId)` 在同一事务内去重。`MaterialBudget(itemId, out reserved, out available)` 只在章节模式为尚未持有、未制作的一次性配方保护强化共用材料；库存不足时预留最多为现存量。装备不得消耗 `bell_cord`。升阶只改目标实例 `rank`，校验阶链、等级和首胜；`CombatBuildFactory` 对当前穿戴实例逐次累加配置攻击。合技能装配时，在 `ValidateProgress` 同时保留装备阶数、十二槽、技能三项检查。

| 实测 | 结果 |
|---|---|
| 原回归 | `ProgressionM2Tests`、`WorldM3Tests` 均过。旧楼层仍可强化 +1，未被章节预留卡住。 |
| 材料与制作 | C1 保底铁/木/残片 6/5/1 全额保护，抽到胸甲只释放 3/2；能支付多余部分 +1、+2，+3 失败只扣一次，逐风战靴仍可制，绳未动。Lv.5 拒绝断门锋；Lv.6 无额外图纸可用 1 残片制作。仅 XP 键及同名 feature 无法代替实战图纸。 |
| 回滚与重试 | 24 格满包拒绝新增；独占 `.tmp`、`.writer`、过期会话写入均拒绝。失败前后内存对象和编码、主档及 `.bak` 字节逐项一致。同号解锁重试成功、重载去重、换号不能重复造；并发同号截潮仅一笔成功。满包原位升阶不占格。 |
| 升阶与预设 | 拒绝错误实例、错物品、跳阶、缺料、缺 `clear:C3-03` / `clear:C4-03`、Lv.49 和未到 Lv.80。Lv.50/80 分别耗 4 潮盐、4 镜晶。按无抽选无隐藏、跳 C1-02/03 的保底库存快照，14 配方共得 18 件含旧剑；三套十二槽共 16 个构筑实例，逐一切换、卸装量差、重载均为同一 `item_0014` 肩甲 +12/+32/+62，物品序号、制作引用、武器 +1 不变。 |
| 历史档 | 用 `b716d4a` / `855361f` 历史写档器生成 v0/v1/v2。20 件旧装备升到 42 格后重载不再扩张，初始阶 0；保留武器 +2、原 A/B 预设和 v2 桥线。仅 v1/v2 有 `floor:3` 的档经既有 `LegacyBridge.Prepare` 转成首胜后能制回响佩饰。v0 没有凭证，不能借材料解锁。 |

**汇合限制**：以上首胜物资为测试输入快照，不代表 `settlement` 的旧掉落已改成 `FirstClear.grants`。工坊不发奖、不补旧材料、不新增结算入口；`floor:3` 证据只由原迁移处理。第三套仅在合成档加空 `build_c`，不自动改正式预设数量。未做 Unity、HUD 或真人战斗验收。开发中间副本 `run-t2s_ydw4/` 清理被自动审批策略拒绝，已由 `.gitignore` 排除，不参与复验。

本次 SHA-256 前 12 位：`schema.patch` ACE2917B612E，`workshop.patch` BE657DC89A1F，候选 JSON 80E43C76916C，`save-v3.patch` 5C32BC9CAB5C，`settlement.patch` 7C6A2BAC70A8，`slot-adapter.patch` 0414186DC39A。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占目录约定由主会话统一交接。
