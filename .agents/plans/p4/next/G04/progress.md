# G04 · 工坊精炼（2026-12-26）

开发包完成，待 J16 合流；未启动 Unity / Player、未接触玩家档、未修改根工程与 J07。

## 合流

1. 用 J07 隔离副本（`.agents/tmp/p4-j07/built-input.sha256` 的 SHA-256 为 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`）。先接 G03 的 `build.patch` 与 `BuildPreview.cs`。
2. 运行 `python -B .agents/plans/p4/next/G04/apply.py .agents/tmp/p4-j16/Project`，末参数可替换为另一个 `.agents/tmp/` 下的隔离工程。脚本从本包 `Assets/` 复制两个新增脚本和 meta，并按工程相对路径替换下述接点。**不必再次复制或打补丁**。脚本先核对锚点、拒绝覆盖已有脚本；若单独在 J07 副本运行，补上相同的 `AddRefining` 聚合前接点。
3. 再接 G05（v5 共用，`ProfileCodec` 已 partial，工坊 `x596–687` 留给追件，`x692–776` 精炼，`x781–891` 留料与来源）。J10 可独立修改 `ForgeTrailHud.cs`。

## 规则与接点

- `Progression/ChapterClaims.cs` 的 `Pay` 在首胜权益落入事务克隆后附上奖励提示。来源簿直接以 `clear:Cx-04` 和 `cx_c04_boss` 的交集为准；两者由首章及 `RegionalClaims` 的实战结算写入。没有第二份可累积的背包物品。旧档载入即可按四个来源各得一枚，沿用旧版 `LegacyBridge` 的有效楼层凭据迁移；不依赖可淘汰的 128 条操作记录。
- `ProfileModels.cs` 增加角色级已炼掩码及 `EquipmentPreset` 两个独立枚举值，克隆无共享引用。`ProfileCodec.cs` 升至 v5；`refining.sources` 是首胜交集的快照，`crafted` 是已付掩码，`slots` 按预设 ID 保存。四枚位值依序 1/2/4/8。旧档空装配，下一次原子提交写入；v5 缺字段、凭据不符、串位、同位叠加、缺解锁、重复或漏预设拒绝。旧档预览不写盘。
- 新增 `Progression/Refining.cs`：`Refine` 一印必成、不自动装配；先炼守门开前刻，督工补选；先炼司闸开后刻，守晷补选。`SetSeal` 免费更换/卸下，只写当前预设，不消耗金币或固定原料。两者均检查进房锁及当前角色档引用，调用 `ProgressionService.Commit`；写锁重试用未变化的档。`CombatBuildFactory.AddRefining` 只追加已装印片的修饰项，不新增命中回调。追斩返 200 ms、精挡下一破势 +10%、本人普攻 +2 MP、≥70% 时本人普攻 +4 MP 和装备走同一封顶逻辑。
- `Features/forge/ForgePage.cs` 详情页右下角 → 新增 `Adventure/RefiningPage.cs`。四行显示来源、已用状态、空位对比、封顶后增量及溢出；点击精炼、装入同位即替换、卸下即留空。切预设沿用工坊上栏。

## 可复核证据

以下命令均用 J07 实际战役、角色源码、`Campaign.json` 与 Unity 托管引用，经 .NET 8 Roslyn / C# 9 编译运行 `Check.cs`。每次仅在 `.agents/tmp/p4-g04/` 内新建独立目录。两次各 **699 项断言通过**；只有基线 `M4Game.cs` 三条未用字段警告。

| 命令（从工程根执行） | `input.sha256` 摘要（含测试夹具） | 结果 |
|---|---|---|
| `python -B .agents/plans/p4/next/G04/check.py` | `c4d603fa4125dd352247453b4d822a80bd86beb63a1ef3782ca8b8495211dbd8` | `.agents/tmp/p4-g04/forge-c39b62tr/results.log` |
| `python -B .agents/plans/p4/next/G04/check.py --g03` | `024dbbe7b86db23a020b58ab38cb8eba83120f88324e7ebee5517daf341186c9` | `.agents/tmp/p4-g04/forge-bdca76av/results.log` |

36 笔无随机掉落标准线合成战斗事件至 90 级；首领四枚、再战、奖励/精炼/装片写锁、v4 凭据 16×16 矩阵、备份与重读、三预设及旧操作隔离、免费改配、房间锁与快照、坏档拒绝均通过。`BattleSimulation` 双目标普攻命中验证 70% 触发、69% 不触发；固定装备组合检查 1200 ms、100%、8、12 上限，守势预览实际 +0%、溢出 10%。

未验：完整 J16（含 G05）、旧版 v0–v3 全历程、实际精挡与追斩逐帧输入、真人界面与操作、召唤师战役。回退：废弃隔离副本，以 J07 重新合流；v5 不降版写回，测试回退请用升级前留存的原始合成档。token 用量或压缩阈值不可读取，无法精确判断 90%。
