# P101 · G13 正式战斗来源试算 · 2026-12-26 上海

`D:/dnf master@0ae590c`，隔离预制。实编 C# 9，双职四地回响、单机抹平者首胜及再战、三队双席均跑输入。**正式池关闭，无正式护石或份数写入。** 没有更改工程、候选、P54、授权表或其他包。未开 Unity/Player、使用真实档、外联、提交或发布。G13 正式工作仍等 J35；不代签同版 D1-Check/J37。

## 复验

根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P101/run.py`。需本机 Python 3、.NET 8 SDK、J26 编译用托管引用和 J26/J30 两份候选。每次在 `.agents/tmp/p4-prep-p101/run-*/` 新建私有目录。按 J26 清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` 取未变源，按 J30 清单 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` 取已交差分，含 J29。另据 J30 输入表取 EchoPilot、RaidPilot、RaidProfiles、ExpeditionFixture，据 P54 输入表取 Budget、Conversion 和 P57 支线协议。脚本逐个锁摘要；仅审查输入后用 `--write` 更新证据。

取证 `run-xnwt82xa`，默认命令复验 `run-v6tpzfh_`。两次均 231 个 C# 源、4,230 断言通过；仅原 M4Game 三项 CS0169。两次逐字一致：

- [输入清单](inputs.sha256) 237 项，SHA256 `758c14668e5dd38ffd4e10e76ceb9501fdd6d3ea29a2ca29a652250c8553a30a`，路径相对 `.agents/`。
- [回放向量](vectors.tsv) 540 行数据及表头，SHA256 `ec5a4d069766cf9eb65f31c585c97f94c76fe974ef9aec5670f2594f95f9d6e8`。`tick` 是成功决胜的 120 Hz 逻辑拍；`0` 表示本行未采决胜拍。`paid` 是每席累计已记凭据数，`progress` 是未出的份数。局号为可重放的合成 GUID，票据随机句柄只在本轮回读比对，不作为份数键。

## 实测

- [单人回放](Check.cs)：六个混合来源合成角色，满图样且旧档为零份。24 场正式回响胜局覆盖两职和四地，胜数从 7 至 11、余片始终 7。12 场单人终局胜局均见完整六段，6 次重战无新 `PendingEndingId`，无首胜重写。另有 18 次不输入导致的实际失败，原场重试才计份。
- [双席回放](PairCheck.cs)：双剑、剑召、双召共 60 场双席胜局，轮流以两席先后入场、切换对应房主账，固定角色席不交换；120 次个人确认含 6 个 `FirstWin`、114 个 `AlreadyCompleted`。每次核原票重开、错席、先确认一席、另一席保持待领、丢 ACK 补领和回放；早到、旧局、已记同票不能多记。同组另跑一次挂机失败和一次同输入练习胜利，两者都不发布。
- [边界与排除](Replay.cs)：按初始种子 104/101/103，四、五份取回响第 9/10 胜，第六份取双席。同一进度混入单机终局首胜和再战，双剑、剑召、双召两席分别在 4/5/6 份首次出模拟件。另三队从零先双席首胜再 17 胜，禁提前后逐席第 6/12/18 胜各出一枚。每席 5 胜后插入四精英、P57 夜航/灯会/演武、镜票、旧档、登录、未确认等反例；还实跑旋风双扫练习通过及入场撤退。84 项不合资格、18 项无凭据，份数和物品不变。未跑四精英及三支线本身的战斗。概率全枚举沿用 P54，不由这里的三个选种样本估算。
- [隔离日志](Projection.cs)：156 次写入，156 次重投无增量；90 次独占模拟账写锁后隔日重开，18 次独占合成 v6 写锁（回响、单人首胜、双席首胜各 6）。日期为逐席模拟标签，包含 2026-12-31 至 2027-01-01，不改系统时间。复核原种子、变种拒绝、落盘与重建、一席锁住不影响另一席、全程与无故障对照的份数和实例序列一致。每笔模拟记账前后比对 v6 文件字节；只有原流程能改合成档。

## 接入和回退

1. [WinSource.cs](Runtime/WinSource.cs) 的 `SoloRun.Enter` 默认关。开启试算后，按一次实际入场捕获 `EchoEncounter` 或只读 `TrialGate.P101Visit`（私有副本 partial 暴露当次 ChapterStep）；原场失败重试沿用对象。`Confirm` 仅接受本次已胜且原结算成功。回响以 `echo:<Number>` 和原 `EchoReceipt.Seed` 为准。终局每次新入场生成 `trial:<visit N>`，不拿首胜标记、档案种子或时间当局号。
2. [PairRun.cs](Runtime/PairRun.cs) 在实际 `RaidBuildLock` 归一构筑上，经 `ExpeditionIntent` 编解码输入、`EraserRaid.Step` 取主机胜局，`Publish` 默认关。显式模拟时经 `ExpeditionSettlement.CommitPair` 按固定席生成票，以原 `RunId` 为局号。个人用 `Resume → TryConfirm` 核档确认后，先记试算再 ACK。`WinStamp` 带原 `BattleSeed`、票和 `P54.Request`；按角色隔离，以 `(Id,Player,stone:share)` 幂等。J30 单人 `P.seed` 和双席房间种子可跨局重复，因此非回响另将局号与固定玩家/角色键混入 `Share.Seed`，保留原战斗种子复核；变主机、时间和重连不重抽。此为试算方案，不是已发协议。
3. 后续在 `EchoCampaign.PayEcho` 的 `Grant`、`Campaign.ConfirmEnding` 的首胜和再战、`ExpeditionSession.RecordBoth` 与 `ExpeditionSettlement.Resume` 成功分支各核一次。**本包用独立合成日志模拟；原 v6 及 J29 票没有新增权益或种子字段。** 正式须让原胜局与待领记录同笔持久化，个人份数、所得实例和凭据同笔提交后才 ACK；不能直接复制此处跨文件试算，尤其不覆盖首笔胜局与独立待领落盘之间的断电缺口。无网络握手、实体双机、真人、强断电或版本升级验收；本机仅重建对象与磁盘回读。
4. 回退只需停用 P101 和私有 `run-*` 合成目录；无生产档迁移。token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占范围内阶段交接。
