# 暮铃镇 · 四章主线配置

这里的 30 张 CSV 是四章主线与单人终局试炼的表源。从仓库根目录用 Node 22 执行；导出不依赖 `.agents/`、Unity、npm 或旧版 `Config/*.csv`。原型与旧场景继续用 `Tools/export-config.mjs` 和 `Assets/Data/CombatConfig.json`。

```powershell
node Tools/export-campaign.mjs --check
node Tools/export-campaign.mjs
node Tools/export-campaign.mjs --tables
node Tools/export-campaign.mjs --verify
node Tools/export-campaign.mjs --tables --verify
```

- `--check` 校验所有源表，在内存重建，不要求已存在导出物。
- 默认导出 `Assets/Data/Campaign.json`，用于 `M4Game.combatConfig`。`--tables` 单独导出 `Assets/Campaign/Runtime/Adventure/CampaignTables.cs`。改完表后依次生成两项，避免客户端加载新配置却仍使用旧奖励表。
- `--verify` 只读对照对应导出物，允许 Windows CRLF。`--out <文件>` 可指定导出或对照路径，按当前工作目录解析。生成失败非零退出；校验通过才创建同目录临时文件并替换单项产物。

## 表与顺序

| 输出 | 表名（省略 `.csv`） | 编辑规则 |
|---|---|---|
| JSON | Animations、Skills、SkillSegments、SkillEvents | 按技能 ID、段 ID 组装。段按行顺序，末段 `end`；事件 `at` 为 0–1 相对时间，按时间排列。`cooldown` 用秒，`frameMs` 和 `hitstopMs` 用毫秒。 |
| JSON | Enemies、EnemyAttacks、ChapterRooms、ChapterSpawns、ChapterEntrances、RiftRules | 招式和怪物双向归属。房内实例 ID 唯一；脚点 X 68–1126、Y 424–582。C1 入口单列，C2–C4 分支见 Nodes。每个 C3 出生实例有独立潮汐规则。 |
| JSON | Progression、EquipmentSlots、Items、Modifiers、Recipes、Enhancements、Ascensions | 等级 1–50，末级经验为 0；12 个装备槽随等级解锁。首通图纸与等级解锁分开配置。 |
| JSON | FirstClears、Dungeons、DropTable、WorldAreas、WorldInteractables、WorldRoutes | 首通材料、图纸与可选掉落池按战斗节点配置；保留山道旧房编号和断桥、钟楼两种选择。 |
| C# | Ledger、Routes、Regions、Nodes、Hints | 每个奖励 ID 只结算一次；首章三路线各 9 步。后续章节两条道岔须共享任务奖励并汇合。校验器遍历 3 × 2³ 条主线，检查不拿隐藏经验时的等级门槛。 |
| C# | Rules、Cues | 单人试炼固定 50 级；顺序为两次起拍、倒流、两次折线、核心。时间单位为 120 Hz 逻辑 tick。 |

UTF-8、首行固定表头、一行一条。字符串有半角逗号时用双引号包裹，内部双引号写两次。布尔值用 `true` / `false`。列表以 `|` 分隔，空列表留空。`offset`、`size` 示例为 `40|-30`、`72|52`。成本和奖励例为 `iron_ore:2|ash_wood:1`，基础属性如 `Attack:12|Defense:3`。节点、招式、技能 ID 还由运行代码及像素图集按名引用，改名时需同步检查相应代码与资源。

表源校验不代替实战回放：新首领变招、双人判定、图集和 UI 的实现仍由运行代码负责。调整数值后需另验战斗、存档及显示。
