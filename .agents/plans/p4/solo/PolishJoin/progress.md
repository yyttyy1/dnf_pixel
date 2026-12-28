# 暮铃镇 · 剑士画面精修离线合流

2026-12-28 上海，`D:/dnf`，`master` 基准 `9a42861f`。已冻结并通知龙和 `win_delivery`。构建认 [SHA256SUMS](SHA256SUMS) 的 SHA-256 `eb00110cd11a6d6c193867e0641eaa0b1ac18f0db85215832bdf056f22efcc57`。只向 `.agents/tmp/p4-battlebuild/run-battle01/Project` 的**独立副本**叠加 [overlay/](overlay/)；父本 `inputs.sha256` 摘要 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f`。无移除。原始工程、玩家档、巡检和现有成品均未动。

28 件：19 份 C# 替换，新增 `CombatSilhouette`、`BattleAtmosphere`、`ArtDigits` 和对应 `.cs.meta`，以及 `Assets/Campaign/Resources.meta`、`Resources/CombatSilhouette.shader` 和 `.shader.meta`。后者需要实际 Unity 资源构建；仅更换旧包 DLL 无法验收遮挡。

- `PolishDepth`、`PolishWarning`、`PolishScene` 基于同一父本三方合入 `CombatSliceView.cs`，保留逐怪剪影、预警分层、场景和脚影及资源释放。`PolishMotion` 提供装备轮廓接口、续招姿态及动作调整。
- `PolishHit` 与 `PolishRail` 三方合入 `FightNotices.cs`，保留跳字与小地图，泄压轨道实体由 `MineCues` 绘制。`PolishDigits` 按两份锁定的 `PolishHit` 父稿接入 `BattleReport.cs`、`ReportHud.cs`，`M4Game.cs` 增加退出释放，未改命中数值。
- `PolishHud`、`PolishTown`、`PolishReward` 分别为战斗界面、城镇面板及结算。未替用户选择正式主题。

十组预演 `.agents/tmp/polish-join/preview-yc0ixkqk/` 与冻结 `.agents/tmp/polish-join/freeze-_h79bp5p/` 三份清单一致。[base.sha256](base.sha256) 摘要 `33207516e8c953b45b2ba8ff0d7934e50ac538eaf76d030627b8ca4579d1b4f2`，[changes.diff](changes.diff) 摘要 `97363078b3fe1ef57afdd661237eb8777036be5184e9d86c8422123654da93e3`。按 Win64 Player 原始响应文件、宏、引用和源生成器编译 262 + 3 份 C#，退出 0，`compile.log` 为空。`report.json` 记录编译证据。冻结前复核全部组稿和运行源码，冻结后重读 28 件、元数据 GUID、变更及校验清单。未启动 Unity 或 Player，实机和资源构建由下游验收。

从项目根运行 `python -B -X utf8 .agents/plans/p4/solo/PolishJoin/join.py check` 核验冻结档；`compile` 独立离线重编，`replay` 从组稿重新合流与冻结档比较，`preview` 只生成临时预览。`freeze` 不覆盖既有冻结档。如需退回，可重新复制只读父本。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组仅写独占目录，阶段交接由龙汇总。
