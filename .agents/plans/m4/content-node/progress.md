# M4 C · Node 内容引用检查样机

2026-12-25，`D:\dnf`，`master` / `ffbfc53`。样机与 fixture 已完成，正式数据有 17 个内容错误。仅写 `.agents/plans/m4/content-node/`，未修改或导出正式配置，未改游戏和 Python 经验检查，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。

## 复现与结果

从工程根目录运行，零依赖，实测 Node v24.16.0。CLI 只向标准输出报告，`--json` 可与两种选项组合；错误退出 1，参数错误退出 2，否则退出 0。

| 已执行 | 结果 |
| --- | --- |
| `node Tools/export-config.mjs --check` | 退出 0，现有正式表校验通过。 |
| `node .agents/plans/m4/content-node/validate.mjs` | 退出 1，16 张表完成检查，缺同名帧 16 + 物品无来源 1；任务两表未提供，分别显示 `not-applicable`。 |
| `node .agents/plans/m4/content-node/validate.mjs --references-only` | 退出 0，0 引用错误、17 警告。仅为分辨阻断原因，不能用作发布验收。 |
| `node .agents/plans/m4/content-node/validate.mjs --require-quests --json` | 退出 1，19 个错误；增加 `Quest.csv`、`Reward.csv` 两个缺表错误，`referencesChecked=true`。 |
| `node --test .agents/plans/m4/content-node/validate.test.mjs` | 8 组全部通过。`fixtures.mjs` 提供有效整链、未知引用、缺失产出和变体，覆盖 CSV 跨行引号定位、任务循环依赖、无效奖励包、占位与重名帧、首通抽选材料上限和缺表。 |

## 已核实的缺口

- `Config/Animation.csv` 共 14 条、20 个不同逻辑帧名。按字符大小写在 `Assets/Art/Characters/` 递归匹配 PNG 文件名。仅第 2 行的 `swordsman_idle_0..3` 命中旧 `Swordsman/Idle/`；第 3 行走路 4 帧、第 4–6 行普攻 3 帧、第 7–15 行追斩/破势/回风守 9 帧均无同名文件。最后 9 个明确写有占位，即使出现同名 PNG，保留占位声明仍会报错。`IdleV2/hero_idle_*`、旧合图与运行时倾斜/剑光都不能替代动作。只查文件名及显式占位，不认证图像内容、五层分件、Unity 导入或绑定。
- `Config/Item.csv:5` 断门锋 `gatebreaker_edge` 无有效来源。新档唯一表外特例取自 `Assets/Scripts/Progression/ProgressionService.cs:433` 的 `worn_sword`；更改新档规则后需同步此约定。其余 14 个物品均找到至少一个候选来源，包括随机池。
- 房间以 `DungeonRoom.Layer` 对应 `DropTable.Room` 和 `WorldRoute.Layer`。按 `ResolveDrops` 的规则对每种材料单独算乐观上限：保底相加，同房首通随机池取单条最大值；允许重复的正权重条目视作有持续来源。只查单份配方/强化，不证明多种材料同时取得、消耗竞用、保底构筑、等级可达或分支能实际通关。等级与房间只检查结构引用，三线路经验和固定种子回放另验。

## 样机契约与接入口

`validate.mjs` 导出 `validate({ csv, frames }, { referencesOnly, requireQuests })`；`tables.mjs` 导出 `readProject(root)`，返回以无扩展名表名为键的 CSV 原文和角色 PNG 相对路径数组。报告含 `tables`、`referencesChecked`、`frames`、`sources`、`issues`，错误提供 `file/line/field/code/message`，行号为原始记录起始行，整表缺失用 0。仅引用模式把缺图、显式占位、物品无来源、材料上限不足降为警告，非法名称、未知引用、断链、任务无产出仍阻断。

候选接口（非正式表）：`Quest(Id,EntryId,ResultFlag,RewardId)` 要求入口指向 `WorldInteractable.Id`，结果标记、领取号非空且各自唯一；`Reward(Id,RewardId,EntryKind,Entry,Quantity)` 用独立明细号，按 `RewardId` 汇成一包多行，允许 `xp,xp` 或 `item,物品Id`，数量必须为正整数。无效明细使整包不能作为来源。交互入口按物品/标记条件迭代展开，防止用自身任务奖励解锁自身。两表均缺默认报告未检验，开启强制模式、只给一张、给空表或缺列均阻断。此接口只用于任务，不替代首章路线的 `RewardId` 台账、领取幂等或存档事务。

主会话审核后，在 `Tools/export-config.mjs` 的 `buildConfig()` 校验阶段、写文件之前接入增量规则。先共用正式 CSV 解析器与带物理行号的原表；复用正式脚本的完整表头、字段数值、常规外键检验，仅合入缺图/歧义/占位、提前结束段链、物品来源和任务闭环等差额。不要直接 import 有 `main()` 副作用的正式导表脚本，也不要让两套解析器成为长期并列入口。正式发布应启用严格模式并要求任务表，现有 17 项与任务表需先由内容负责人补齐。
