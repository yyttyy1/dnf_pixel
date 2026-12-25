# M4 单一导表候选｜2026-12-25，隔离验证通过，发布仍阻断

`D:/dnf`，`master` / `ffbfc53`。只写 `data-bridge/`。主会话、槽位、技能、工坊、章节领取组共用 [成长表](candidate/Config/CharacterProgression.csv) 和 [Unity 候选](candidate/Assets/Data/CombatConfig.json)。未改正式配置、导表器或运行时，未运行 Unity、写玩家档或提交 Git。token 用量或压缩阈值不可读取，无法精确判断 90%；本包作为独占目录内阶段交接。

在工程根目录用 Python 3.10+ 和 Node（实测 v24.16.0）：

```powershell
python -B .agents/plans/m4/data-bridge/build.py --write
python -B .agents/plans/m4/data-bridge/build.py
node .agents/plans/m4/data-bridge/candidate/Tools/export-config.mjs --check
node .agents/plans/m4/data-bridge/audit.mjs --strict
```

前两条均实测退出 0。`--write` 读取所有上游表与模块，在本包临时目录重建、验证，再更新 `candidate/` 及两份报告；无参数完成同一套重建后逐文件比对，不覆盖已有候选。构建器实际执行原工程 `--check`、副本 `--check` 与完整导出，并调用最后一条严格内容检查，保留其非零状态。第三条仅核数据结构和跨表引用，当前退出 0。第四条**退出 1**：28 个缺帧、2 张缺表，不能依靠构建成功判定发布通过。未知输入、未授权旧字段覆盖、基础导表器或级别补丁锚点漂移、引用断链、候选残留额外文件会使重建失败。

- [report.json](report.json)：原表与候选导表摘要、三份结构等价核对、XP 与装备路线、技能实际跨级、16 个错误样本的拒绝原因和文件指纹。反例均只在临时副本破坏一个条件，直接跑完整导出并确认已有三份输出字节不变。
- [content-report.json](content-report.json)：同样开启 `requireQuests=true` 的正式表、原版检查器读候选、适配检查器读候选三套完整诊断。逐项保留源表、行号、错误代码、物品来源与缺帧名。原版读候选会把 8 个新增槽位标记判未知，9 个首胜配方判无等级来源，另有材料不足 1、无来源 16、新表未处理 4 条警告。适配版把四张扩展表交给导表器逐列校验，再用实际导出的槽位、图纸、首胜包和可选池做来源检查；原三层保底不和首胜包相加。31/31 个物品有来源，包括非必得抽选物品；保底并行消耗另由装备模型验证。

## 合并与消费规则

- [merge.py](merge.py) 基于正式 16 表，四张技能表仅追加，物品、配方、效果按 ID 合并。只接受 [六个旧字段修订](candidate/Planning/Overrides.csv)，新表为 Slot、Preset、FirstClear、Ascension。`Planning/` 放原稿和规划联查输入，不能当运行时配置。`Planning/ExperienceLedger.csv` 合并四章 40 键，`Node/Region/EnemyPlan` 为 C2–4，首章 `EncounterC1/RouteC1` 独立输入。
- [assemble.py](assemble.py) 仅读取 `level-cap.patch` 中 Node 导表器七段差异，引用 `slot-adapter/slot-schema.mjs`，在副本内接入 [campaign.mjs](campaign.mjs)。导出 26 动画、8 技能、24 段、10 事件、90 级、20 装备、11 材料、14 配方。`equipmentSlots[]` 含 `slot/name/group/level/unlock/legacySlot`；`firstClears[]` 含 `nodeId/rewardId/grants[{itemId,quantity}]/blueprints[string]/optionalPool`（0 无抽选）；`ascensions[]` 含 `id/item/fromRank/toRank/name/materialCosts[{itemId,quantity}]/requiredLevel/unlockFlag/attackDelta`。三套 Preset 是定义 ID 模板，只校验，存档应使用实例 ID。
- [成长原稿](candidate/Planning/CharacterProgression.draft.csv) 与 [逐词裁决](candidate/Planning/UnlockReview.csv)：Lv1–9 与正式表一致，Lv10 门槛 0→500，Lv90 封顶。保留旧 7 词，新增 4 技能、8 槽位、1 配方；Lv2 `equipment.accessory` 映射项链，Lv30 `equipment.necklace` 仅旧别名，不进成长表，手镯照常开放。补 Lv20 腰带、Lv80 耳环，Lv10 `equipment.head` 对应头肩。8 个 `feature.*` 移入待审。下游不可再叠加会回退解锁的旧候选表。
- `recipe.forge_steel` 仅 Lv30 解锁，`Recipe.Id=forge_steel` → `Item.Id=rail_shoulders`，反链 `RecipeId=forge_steel`，需轨铜 3，不是 `recipe.rail_shoulders`。标准无隐藏在 `c2_q04_bell` 够级并备料。`gatebreaker_edge` 正反链同 ID，武器 Lv6、空解锁词、残片 1。实际 C1-04 首胜给残片 1，无隐藏到 Lv9，可制作。二者均零金币、不可反复。其余含 9 个首胜配方图纸和 2 个升阶图纸，须真实首胜，捷径补 XP 不能发物品或图纸。
- 直接以合并后输入复用 `regions.check_graph/replay` 和 `equipment.audit`：384 个经验组合，24 个不做隐藏；主线 1,880 + 15,163 + 27,193 + 32,197 = 76,433 XP，隐藏额外 7,120。24 个装备组合按 24 格算，保底 18 件可同时满足 3 套模板。标准 AAA 的 16 种隐藏选择中，招架有 8 种在 `c3_c01_clear` 已达 Lv40，另 8 种在 `c3_q01_tide`；四技均按 Lv20/40/60/80 跨级，不用举例键当硬前置。天落必在第三章首领首胜后跨过 38,906 XP。

## 接入冲突与未决项

| 问题 | 本候选处理 | 接入前仍需 |
|---|---|---|
| 美术与任务 | 旧 16 + 新 12 缺同名帧，其中 21 个显式占位；`Quest.csv/Reward.csv` 缺表 | 补帧和真实任务入口、产出，重新严格检查。XP 台账不替代任务表 |
| Lv90 里程碑 | 两个未批 `feature.*` 未导出；按真实解锁列报告 `emptyMilestones=[90]`。没有将地区组原稿的“每十级非空”结果套用到候选 | 确认试炼入口或其他新选择；满级本身不能绕过 C4 首胜和结章条件 |
| 章节与战斗 | 只核 3 个新地区、21 节点和 9 个敌人规划引用；实际敌人仍为原 3 个，世界仍为原 3 区域。C1-03、`ENDGAME_TRIAL`、技能门控、快捷槽非实际战斗接入 | 确认各组战斗规则、任务与单人试炼，再接地图、动作与实战回放 |
| 双重结算 | 旧 `DungeonRoom` 的 +1 门槛、`DropTable` 原 XP 与保底保留给旧入口；候选 M4 推演仅用章节账本和实际首胜包，抽选仅取旧池非保底行 | 按入口分流，禁止重领，统一档案原子事务及迁移规则。满包回滚、强化预留仍需实测 |
| 容量及序列化 | 正式 20 格，抽选最坏 22；24 格仅测试条件，现有 C# 不自动消费扩展字段 | 与容量、槽位、工坊、结算组统一模型；旧别名和实例迁移需专门处理 |
