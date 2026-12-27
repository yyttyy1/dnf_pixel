# P73 · v1.0 冒险手记统一追踪 → J34

2026-12-26 上海，D:/dnf，master@0ae590c。J26 独立预制已完成，未接正式候选。只写本包与 `.agents/tmp/p4-prep-p73/`。未改共享工程、上游资料、P40 技能或玩家档，未开 Unity/Player、未提交。

**重放**：工程根执行 `python -B .agents/plans/p4/prep/P73/check.py`。固定 J26 `candidate.sha256` = `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，逐项核对并复制所用运行时 C#、人物代码、Campaign.json、两版城镇掩码。在独占目录新建 `run-*/Project`，复用 `next/G08/check.py` 的 C# 9 编译器（.NET 8、Unity 2022.3.62f3 托管引用），无需启动引擎。默认模式核对证据，不写本包。输入、处理后文件与复验日志见 [inputs.sha256](inputs.sha256)、[changes.sha256](changes.sha256)、[results.txt](results.txt)。[evidence.sha256](evidence.sha256) 摘要 `0975179bc74d12b0cc06f698feb50f4f2a9d345dbe8c2cd5753a8625b3a2bae5`。首次生成 `run-mdqvohtp`，独立重建 `run-7rtz0x0n` 一致；仅 J26 原有 M4Game 三个未使用字段警告。

**接入**：在独立接收副本里，用 [wire.py](wire.py) 的 `apply(project)` 按唯一锚点接线，参数为 `.agents/tmp/p4-prep-*/…/Project`，拒绝硬链接或原件；返回变动文件及规范化 LF 差分。或将 `Runtime/JournalTasks.cs`、`Runtime/JournalHud.cs` 和配套 `.meta` 放入 `Assets/Campaign/Runtime/Adventure/`，按 [rules.patch](rules.patch) → [hud.patch](hud.patch) 依次合并到 J34 副本；两种方式择一。只取相关方法，勿以整文件覆盖其他候选。HUD 独立差分不改 `Skills()`、`GuideKeys()` 或技能按钮；`WorldDriver` 两段分别是旧指路生命周期和手记复用输入轮询，`CampaignTown` 仅刷新缓存、旧传闻到达逻辑。测试 `Check.cs`、`Capture.cs` 不进入交付工程。回退时反向撤掉这两组局部修改和两个新增类型（含 meta），无存档迁移。

**运行接口**：`Campaign.ReadJournal()` 保留四章摘要，附 `JournalBook.Tasks`。`JournalTask` 含 `Id/Chapter/Category/Title/Goal/Place/Contact/Progress/Reward/Site/Done/CanTrack/Primary`。主线同时显示当前必须交付的委托，已完成项归档；传闻只列当前角色已知的线索，未开放不给解法、目的地或追踪按钮。实战用 `clear:`，交付用 `claimedRewards` 和 `ChapterGraph`，选路只列实际分支，勘察合计只取未领部分，缺战按原 `PatrolOffer` 与 `ChapterGate` 顺序。首胜奖励取本职业包、炉印和图纸数量，随机项不猜结果；历史经验为基础额度，待领取按等级上限显示。16 处常规战后交付外，首章简报、修复、分支与终局仍走原菜单。委托册共用该 `Campaign.Marks` 的原 `BountyBook`，12 项从已知房间和原统计读取，不新增领账点。

`ShowJournal()` 进入四类、每页 5 项；实际映射左右切类、上下选条、交互追踪/取消、暂停返回，按钮可点。`TrackJournal(id)` 重读可用目标。角色会话只存一个临时 ID；`JournalLead` 见证档案替换或原委托册领奖后回到主线，终局已完成则不强推再战。与旧传闻引路、五门标路互斥，沿原 `DrawGateLead` / `GuidePath` 到实际地点；奖章可领时提示打开原委托册，不画虚构地标。读手记、追踪、误答、撤退不结算；换角或重开不保留追踪。

**已验**：两次全新副本各通过 2,156 项断言。双职 × 普通/桥/钟，六路覆盖四章、每路 16 场通关事件、四则传闻、12 项讨伐达标、终局前后。另验半途改道只补 570 经验，实战 2/4；首章整段补差 690 经验后仍为 1/4，补打两房不补发 XP。实际公告栏、修复二次确认、南门选路、地标错答/重试、原领章和写锁、主备与奖章字节对照、换角名册、回访不重领。两张 J26 掩码共 16 条真实路径。`Capture.cs` 另取同次接线后的手记方法，替换绘制调用为记录器，验证按 K、解绑提示、翻页、取消、原委托册入口及 43 条归档文本与控件边界。

**边界**：战斗胜利/撞墙以合成信号喂原结算，终局已完成态通过合成档置标，未演完整战斗和终局结算；输入重放在动作缓冲层，绘制器用估算字宽，不等于实体键鼠、Unity 排版或真人验收。J34 同版合并后仍需检查窗口缩放、长键名、真实字体、操作手感及其他并行变动。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本文件交接。
