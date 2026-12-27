# P57 · 三支线纪念和灯会选景 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`。J26 + P30 + P57 隔离副本已通过 93 项合成档检查，供 V13-Join → V14-Join → V15-Join 依次接入。没有更改正式工程、真实档、J29 或其他包。未提交，未启动 Unity / Player。接口已送 P42、P45、P48、P49、P72。

## 接线

1. [wire.py](wire.py) 用于**含 P30 的原始接线基线**。首次在私有 V13-Join 副本执行 `python -B .agents/plans/p4/prep/P57/wire.py .agents/tmp/p4-v13-join/Project 13`。脚本要求锚点唯一，改 `M4Game.cs`、`Campaign.cs`、`CharacterRoster.cs`、`CampaignDataFolder.cs`，把 [Runtime](Runtime) 三源和 [AdventureUpgrade.cs](Integration/AdventureUpgrade.cs) 编进战役程序集的 `Features/side_adventures/`。合流方统一补 `.meta`。已有接线时不要重复应用；后续版本只把 `M4Game.Awake` 中 `UpgradeAdventures`、`MarkFirstCampaign`、`new SideStore` 三处版本数一起升为 14 / 15。先 `RosterSavePath()` 走原双损检查，再做整树迁前检查，构造 `Campaign` 后注册 `game.Sides`。P30 的旧 J25 补丁在本包验证时仅对齐 J26 的 `ShowHomecoming` 上下文，正式合流不重贴。
2. [SideKeepsakes.cs](Runtime/SideKeepsakes.cs) 定义 `DnfPixel.SideAdventures.ISideKeepsakes`。读取 `game.Sides.State`，以 `CharacterId` 核对当前席，`MistSail` 派生 `FerryLamp`，`LanternUnlocked` 开两景和 06A，`Scene` 与 `QingTang06A` 分开选择，`MirrorBadge` 单双共用。预览、取消、资源缺失都不调用 `Choose`；仅确认时传两个最终值。选景失败保留已提交选择，重按确认；不会改动 `ferry_pier` 或补发旧终局权益。
3. [SideStore.cs](Runtime/SideStore.cs) 使用真实 `EchoLedger.Open` 的四章条件；每局生成一次 `Guid.NewGuid().ToString("N")`，仅在终战胜利后调用 `FinishSolo(activity, runId, cleared, practice)`；释放本房构筑锁后重试。只给已确认角色的 `unlockedFeatures` 添加 `cosmetic.adventure.<稳定角色ID>.<活动ID>.first` 及选景键。无经验、战斗物品、份数或隐藏标记。重复胜利 `AlreadyApplied`；失败、练习、越版、无资格 `Rejected`。
4. [SideRequest.cs](Runtime/SideRequest.cs) 将局号、活动、角色 ID 与角色盐及可选原票做规范校验，先写 `save.json.side.pending`，再经 `TryCommitAtomic` 写主档；成功后补齐含纪念的备份，再清待领。`Retry` 时保留结算画面，`Pending` 锁角色页、退场和切席；重启从原请求续办，不恢复战场。已提交但清票前中断只核对原奖。若整个目录拒写到连请求也不能建立，本进程保留请求；需解除拒写后原地重试，不能承诺此时强退可恢复。
5. P49 调 `FinishPair(runId, ticket, confirms)`，回调按原局、固定席、房主已提交原票或已接受快照授权，P57 仅识别 `mirror.v1`、局号、`badge`、角色和票面规范；联机待领拒绝单人 `Retry()` 代领。P49/J29 独占联机记账及回执，成功或已领后仍由 P49 核主档再 ACK。正式 V15-Join 应给 P49 注入同一 `game.Sides` 实例，并在 `PairPending` 提供原房主重连/原账本恢复通道；本包不生成房主票。P49 的真实票与会话合测由该包另记，本包使用独立票面和回调夹具。

## 复验及回退

从仓库根执行 `python -B -X utf8 .agents/plans/p4/prep/P57/run.py`。需要本机 Git、Python、.NET 8 和 J26 离线托管引用。固定 J26 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，逐份验证所取源码、数据及引用清单；复用 P19 离线编译器、P15 合成角色夹具和 P30 整树复制。每次仅写新 `.agents/tmp/p4-prep-p57/run-*/`。本次 `run-2q2gls1y` [195 项编译输入](evidence/inputs.sha256) `92437b62bcf559955e0acdd1d7761f3550d85f15ccb60f5145218565018dcabc`；Windows64 C# 9 [188 源](evidence/runtime.log)、.NET 8 [191 源](evidence/build.log) 均通过，仅原 `M4Game` 三处 CS0169。

[93 项实测](evidence/checks.tsv)包括首次建档、无支线字段的 v6 合成档直接进 V15 与逐版 V13→14→15、同显示名先后复用、剑士和召唤师切席、关灯/铜叶/纸鸢 × 06A/06B、三支线写锁连续两次重启与确认恢复、带待领跨席及建角被拒、已写未清、练习和错票、单/双顺序互换、主坏备好、双损、未来版主/备、陈旧会话、旧版副本重读。比较去掉本包字段的完整档案编码；未跑旧版本实体程序、真人、双机、强断电或正式 V13–V15 同版验收。

旧版缺字段按未领、关灯、06B 解释。首次升级在用户档同级生成 `<档目录>.before-v<目标版本>-<GUID>`，保留主备、名册及全部旁档；校验后才写 `adventures.version`。未完成的 `.partial` 不能用作迁前档。回退必须保留新版档，使用对应完整备份的独立副本及匹配旧程序；不要把新版档覆盖回旧版。新建空目录由战役建好首席后再落标记。双损仍由原角色恢复入口处理。

token 用量或压缩阈值不可读取，无法精确判断 90%。按独占范围在此交接。
