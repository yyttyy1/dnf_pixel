# J30 · 正式远征同版开发候选

2026-12-26 上海，`D:/dnf master@0ae590c`。**交 J31、J32、G11、J45 同版复验。** 只读 `.agents/tmp/p4-j30/Project`，五目录 2,235 项；同级 `candidate.sha256` 摘要 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`。[清单副本](evidence/candidate.sha256)；相对 J26 [87 项变化](evidence/changes.sha256)，增加 70 项，更新 17 项，无删除。根仍 J07。本候选是双席开发版，不作为实机、人工、三四人或发布签出。

## 还原与检查

从仓库根用 `python -B -X utf8 -u .agents/plans/p4/next/J30/verify.py` 只读检查；`python -B -X utf8 -u .agents/plans/p4/next/J30/build.py` 从头新建 `p4-j30/rebuild-*/`，含合编、回环、回退。需本机 J26 五目录、既有 C# 9 托管编译器、.NET 8、Python、Git 和 Node。`rebuild-15844hky` 已实际复现同一清单、252 断言和完整回退，局号、战斗种子、角色编号与序号随运行变化。

1. 新复制 J26 五目录 2,165 项 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。私有原形 P13–19 仅一次 `P19/SeatCheck/Seats.patch`，核原 E2。顺装 J28 9 项、J27 23 项、共享源 J29 与 G10 各 6 项，再将 P15/16/19 Runtime 及 meta 放入 Adventure，最后 J44/apply.py 自带 P17。中间 2,233 项等于 J44 `a520e51b63a48ff3d1c516a170a44fe5aa896be4ab3a8d58e80fb937d3d56e28`。不贴 TrialHooks、Driver 或第二份 P17。
2. 仅上述中间树可贴 [J30.patch](J30.patch)，19 项，`a1ce52eb5c2cb6eaf64844a03cfd682cd943774ac056a0a54e2f40fd2c4aa0db`。下游直接读已贴完的 `Project`，不要重复接线。双导出与旧表 [校验一致](evidence/tables.log)，758 个 GUID、287 个资源路径、14 个场景引用通过。Win64 C# 9 实际运行层 216 源 [仅原 3 项 CS0169](evidence/compile.log)。[复验清单](evidence.sha256) 14 项 `307a7c70eea127202fb169b4b109d309f62f0ba149d5ce1b5bed4995025a922a`，不含自己和此说明。[输入 77 项](evidence/inputs.sha256) 相对 `.agents/`；[本地原件](evidence/originals.sha256)、[149 源回环](evidence/compiled.sha256) 相对 `.agents/tmp/p4-j30/`。
3. 回退时弃用 J30 工程副本，把 `.agents/tmp/p4-j30/rollback.zip` `4aeb6ae5fa04afba6ab435f38a8e322a53355e7e319b0562e2229045998fac1e` 解到新的空 `Project`，按同级 `source.sha256` 核 J26。`restore-eqv_04vu/Project` 已实际逐项恢复 2,165 件。角色 v6、名册 v2 和远征旁档完整保留，不拿回退工程覆盖新进度，不混用新旧网络版本。

## 关键接线和验证

- `M4Game.Awake → ConfigureExpedition` 传本机 DataFolder、原始 `Campaign.json` 字节、未投影目录、keys 和本角色 Service。F3 或南阵，Enter 创建、Shift+Enter 加入。J22 双剑练习有独立按钮，召唤只显示正式选项。`ExpeditionHall` 在正式开房时重读实际名册，校验选中角色、职业与保存路径。首用在该角色 `save.json` 同目录原子创建 `expedition.id`，遇损不重置。预握手 `DuskHall1 / 0.9-J30` 交换公开身份和显示名，房主每房新 GUID；ID 字典序确定角色席，房主可为任一席。原 LanPeer 连同未读队列交 E2，短断走原 E2。实际网络验证仅绑定 127.0.0.1，游戏内沿用 LanPeer 局域网范围。
- `ExpeditionSeat.Controls.LocalAction` 接菜单、静音、确认和重试。菜单可离队回厅或回镇，队伍计时继续。J44 南阵与北门双确认、G10 构筑锁、J27 同帧 HUD。`Campaign → TrialGate → TrialRoom` 单人改用同一 `EraserRaid` 与 `CampaignTables.Cues`，G10 单席重建后由原旅程接管锁；保留原试炼信号、角色动作、写锁重试和结局标记。单人回放用 `game.Trial.Sample` 与 `RaidPilot.Next(f,0).Combat`，旧单人仅追目标攻击的向量不能替代折线占位。单人未引入额外远征账本。
- 房主账本 `DataFolder/Expedition/*.win`、`*.ack`。重开原房主的正式厅，按本席 ID + 名册角色键取未确认原票。`ExpeditionView.Recover` 核手中 E2 快照或房主原件，J29 Resume → TryConfirm 重读主档 → 原票 ACK，确认前阻止本席准备。没有房主已提交的原件不能补造。首胜统一 `ending:ENDGAME_TRIAL`，练习不写。后续 J34 迁档需一并保留各角色 `expedition.id` 和房主 `Expedition/`。
- [Probe.cs](Probe.cs)、[probe.py](probe.py)、[252 项结果](evidence/results.txt)、[74 条轨迹](evidence/trace.csv)。合成 50 级：两职单人 C、种子 103，原地图进门、失败、重试、六段、锁写后重试、重读；J22 建房、准备、进入练习和回厅，未分配远征 ID、主档不变。SS/SM/MM 每对 A/B 同档换主，各 2 胜 2 战中重连，6 场各六阶段，开房和入场走 F3、Enter、Shift+Enter、南阵、候钟埠、北院。初胜正常交班 720/728，重战返镇 782/602。双召首场胜后模拟一人已写未回执、另一人未写即关闭，重新读取同档另开第 7 房，双方收到完全相同旧票，客机加写锁失败后重试，原主档未重复写；每角色持久首胜 1 次。输出的随机房号前 8 字节按小端 UInt64 作种子（`Guid.ParseExact(room,"N").ToByteArray()`）。

实测是同进程双端真 TCP。J43 夹具代替引擎画面与按键，保留真实 LobbyPage 逻辑、LobbySession、CoopDuel 输入逻辑、世界导航与地图资源。战中试静音、暂停和恢复后以 RaidPilot 编码到 Link.Advance；未实按完整战斗。设置页和音效由边界替身处理。实体双机、延迟矩阵、共享交付与断连故障广测、实体控制器和真人手感待各席，未启动 Unity 或 Player。只写本包和 `p4-j30/`，未碰根工程、上游、真实档、共享记录或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在此交接。
