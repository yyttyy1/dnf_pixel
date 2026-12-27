# P89 · 跨版档案迁移与远征首胜确认

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。已交 V15 预制、独立首胜修复交 J33/J34，均只在 P89 两区实跑。未提交，未接根工程、真实档或正式候选。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占约定在本页交接。

## 独立优先项：J29 首胜 ACK

J30 与 P74 `joined` 的 `ExpeditionSettlement.TryConfirm` 原来只核主档。实测两职收到首胜后立即确认，`.bak` 仍无首胜；接着破坏主档，读取备份没有终局旗和本局凭据，房主也已无待发票。只贴 [Receipt.patch](Receipt.patch)，目标 `Assets/Campaign/Runtime/Adventure/ExpeditionSettlement.cs`，`e50ac9ce…2048e → 78763188…7793`。**不必等 V15，也不依赖 P89 其余增量**。在独立副本根先 `git apply --no-index --check <补丁绝对路径>`，通过后去掉 `--check`；加 `--reverse` 单独退回。重复接入时由下述 `wire.py` 辨认已贴内容。

承认领票前仍核局号、席位、结果、主档与服务等值。即使回执丢失后此次返回 `AlreadyCompleted`，也要核备份的终局和原首胜凭据；备份缺少时仅用刚读出的主档、同一带职业目录和已观察字节的 `ProfileStorage` 原子写回，复读主备后才允许确认。旧服务、占用、写入失败拒绝 ACK，原票保留。无重发、无协议或奖励格式改动。已误确认且主档已损、原凭据已丢的历史个案不凭空补发。

`python -B -X utf8 .agents/plans/p4/prep/P89/receipt.py`：以 J30 `ca5f03dd…765c` 与 P74 `joined` `ddf3432d…5101` 的各自真实运行源码合编原版和补后版本。`receipt-9hv7t16l` 两版各 8 项复现、34 项修复对照，包括锁写、重开原票、旧会话落后 19 金、再次获胜、损坏主档后保有原凭据恰一次，反向补丁逐字节一致。见 [原始指纹和结果](receipt.txt)、[双职用例](Receipt.cs)。未跑网络或房间模拟，调用实际 J29 `CommitPair → Resume → TryConfirm → Acknowledge`。

## V11–V15 迁移增量

工程根执行 `python -B -X utf8 .agents/plans/p4/prep/P89/check.py`；可传 `--project` 指向同指纹、父级有 `candidate.sha256` 的 P78 副本。使用 Python、.NET 8 C# 9 和 Unity 2022.3.62f3 托管引用，重新生成合成档并另从归档回放。工作目录为 `.agents/tmp/p4-prep-p89/run-*/`，每次新建；默认不更新包。J30 清单 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`，取其派生 P78 `f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50` 已含 P73、四精英，V12 起按 P80 接 P40，接 P88 的 `profiles`（P30/P36/P74）和 V13 起的 `sides`（P57）。只取存档测试实际需要的输入；未装三张支线地图。各版另编运行程序；V15 另编无 P89 的对照。详细见 [输入](inputs.sha256)、[五版源清单与差分摘要](outputs.sha256)、[逐进程结果](checks.tsv)。

接线：在 P88 允许的独立未冻结 `Project`，用 [wire.py](wire.py) `apply(project, version=15)` 或 `python -B .agents/plans/p4/prep/P89/wire.py <Project> --version 15`。每版从其未贴 P89 的工作副本出发，P88 完成当版 `bump` 后执行一次；不要将带 P89 的 V12 副本直接叠装 P57。版本、上下文、链接、目标冲突及双贴先拒绝再写入。V11/12 的离线入口示例见 [check.py](check.py) `stage`。通用 [ArchiveFence.cs](Runtime/ArchiveFence.cs) 配合 P30 `Ready`、J20 `ProfileRecovery.Newer` 和 `ProfileStorage.AcquireWriter`：读名册前检查版本、两份名册和各席主备、J29 编号及首胜归属、凭据与回执；旧会话在写锁内重查标记。保留 J20 双损恢复入口。V11 未标记；V12 在首次新增召唤技能可落盘前启用 P57 同一套整树备份逻辑，V13–15 接原 P57。所有版共用迁移互斥锁，升级只新增或替换 `adventures.version`，不改 v6 内容。上游未接本增量的旧程序无法主动识别新标记，禁止让其直接打开新版档。

`run-0r_3frhx`：五版 + 对照编译通过，仅原 `M4Game` CS0169；71 进程、1,562 项 C# 断言通过，另核逐文件树、双贴停止、完整迁前档和回退副本。V11 原召唤配装 → V12 补学折返令后，直接用 V11 编解码器可复现错误回落至旧备份，修后在开档前拒绝。未补的 V15 同版开档会漏过高版本名册备份及非当前席备份；修后拒绝。覆盖分步 V11→12→13→14→15、V11 直升 13/14/15、角色同名复用、切席、重复开档、写锁、双损入口、已开启 V11/12/14 的两席在升级后拒写、V13 请求跨两次重启到 V14 领取、选景、V15 演武后补领 J29 原票。P73 读手记与角色委托、装配、首胜、衣橱及精英纪念同时存在。四章 36 权益由 P15 合成进度生成，精英框是夹具预置，支线胜利信号调用实际结算；不代表战斗通关。

[六套实档夹具](fixtures.zip)（[哈希](fixtures.sha256)）：每项均为可独立解出的完整 `CampaignProfile`。V11 原配、V12 已补学、V13 有未领首航、V14 已选纸鸢和 06A、V15 已领演武及远征、Jump15 跳过夜航灯会。退出所有窗口，保留新版现场，以匹配读档版本和独立用户目录中的完整迁前副本回退，禁止把 `.partial` 当正式备份。代码可弃工作副本重建；单独首胜修复可保留。整包 [证据](evidence.sha256) `621babda3ca699ad19cff0893abd7af8e7dce943637d54cb3cf8111cb557b117`。未启动 Unity/Player、真人、实体双机、真实断电或正式同版验收。
