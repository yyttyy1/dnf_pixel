# J29 · 双席结算与恢复 · 2026-12-26 上海

**J26 + E2 + J29 隔离版已通过。** 三配队各用同一对合成档互换房主，本机 TCP 六房，6 败后 6 胜、24 次断开重连，逐份核对 6 份双席战果与 12 份独立回执。6 名角色各领首胜一次；第二间房 6 次只确认。每间房两次同时修桥仅扣发起世界一根铜丝绳，原预设和个人档各归原席。供 J30 取用，未代签 J30、J31 或 G11。

## J30 应用顺序

1. 在 `D:/dnf/.agents/tmp/p4-j30/` 下新建隔离副本，仅取 J26 `Project` 五目录，复核 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。原目录形态放 P13–19，按 [固定席工作单](../../prep/P19/SeatCheck/progress.md) 先套 `Seats.patch`；P15 三源不变，已采用 E2 的角色席顺序，不二次交换。J26 已含 LanPeer，不再贴 J22。此包验证时用 P13 的 TrialHooks.patch 提供战斗接口，正式由 J27 负责，勿重复应用。
2. **先 J29，再 G10 等 P19 差分。** 从仓库根执行 `python -B -X utf8 .agents/plans/p4/next/J29/apply.py <隔离副本中含P13到P19的父目录>`。脚本仅接收 J29/J30 私有目录，核 E2 五份源文件后套 [P19.patch](P19.patch)，在 `P15/Runtime/` 新增 [ExpeditionSettlement.cs](Runtime/ExpeditionSettlement.cs)。也可按相同顺序 `git apply --no-index` 后复制该文件。六个输出与 [runtime.sha256](evidence/runtime.sha256) 逐项一致后再动后续共享脚本。[P15](../../prep/P15/progress.md) 的 Ledger、Owner、Payout 与新增文件一起编入战役运行程序集；最终统一放置路径与 `.meta` 由 J30 负责。`Checks.cs`、`Checks.patch`、`Driver.patch`、`Verify/` 均仅供测试。
3. `ExpeditionSession` 在 P13 胜利终帧进 `CommitPair`；房主只在一份 `.win` 完整落盘且两张原票均可读后同时发布。战果阻写留住战斗终帧和同一局号。两端分别释放本局构筑锁后，`ExpeditionView.Claim` 调 `Resume`，核对对应房主待发票或本席最新快照、角色路径和当前主档；战斗中或回响待结算先返回 `Retry`。原 P15 以 `RunId + PlayerId + ending:ENDGAME_TRIAL` 记个人首胜凭据，沿用角色的 `TrialGate.CompletionFlag` 跨局及离线去重，两者同一笔 v6 替换。无物品、回响片或经验增量。练习独立，不调用正式会话，账本也拒练习或败局。
4. `Confirm` 通过 `TryConfirm` 重读当前主档；即使调用者给出成功枚举，错席、无落盘证据和已失效的局号也不能发送。以当前票的持久首胜键决定交班或普通回镇，写后丢回执重开仍走首次交班。收到 ACK 后房主验证当前地图票、席位、原凭据再写 `.ack`。写锁失败保持待处理；客户端拿当前快照重试，等房主清票才算确认完毕。P19 `RepairBridge` 继续走 P15 的 `ExpeditionDelivery` 和原 `WorldService.Repair`，按发起世界和地标去重；不作为入场费。
5. 本地角色必须由已握手的稳定 `PlayerId`、同一玩家名册根、名册 `CharacterId` 提供。原房关闭后，房主重开本人原账本目录，通过 `ledger.Undelivered(owner)` 恢复未回执的原串；只同步到原角色。持档端用 `ExpeditionSettlement.Resume(service, owner, ticket, confirms)`，其中确认依据为房主原票或已接受的本席同步记录；`TryConfirm` 成功才回传原串，原房主 `ledger.Acknowledge(owner, ticket)`。一人已经确认的旧局不能再建一对新票。已测关闭存储后重开、单席已确认的恢复和短断真实回环；大厅重新连接上一房主补发旧局的 UI/跨进程通路由 J30 后续联验。

## 验证与证据

仓库根执行第一条可重建和复验；第二条只读复核封存证据。需本机 .NET 8、Git、Python 3.13 和 J26 离线编译引用。所有中间输出仅在 `.agents/tmp/p4-j29/run-*`，不启动 Unity 或 Player。

```powershell
python -B -X utf8 .agents/plans/p4/next/J29/run.py
python -B -X utf8 .agents/plans/p4/next/J29/verify.py
```

终版 `run-hrmf6nz8` 两步通过。只读 J26 的 2,165 项文件前后均一致。Windows64 C# 9 离线运行层 206 源、.NET 8 验证 214 源，均仅原 M4Game 三项 CS0169。P15 的 [60 项异常回归](evidence/checks.tsv) 同版全过，另测一侧已写 ACK 后重开原账本、战斗中不补发、不同预设、练习零落盘。见 [运行输出](evidence/result.txt)。

- [六房矩阵](evidence/matrix.csv) 与 [450 条轨迹](evidence/trace.csv)：双剑、剑召、双召，每组先 1 后 0 任房主。角色 0/1 保持 `player0/build_a`、`player1/build_b`。每间在按住移动、胜局战中、领取前、写后未确认四处用 127.0.0.1 TCP 断线重连。一次共享写锁失败、双按重试、胜局账本阻写、双方个人 `.writer` 锁、客机 ACK 阻写逐间实测，原票重连不变；首次写锁重试，已完成时即使不能写也只回执。战败无待领，返镇落点初胜 `(720,728)`，之后 `(782,602)`。
- [12 笔核账](evidence/balances.csv) 按局及席列发放结果、持久首胜键和战果、回执、档案摘要。`profileSHA` 为换房主两间房结束后该角色最终档；运行中还在每次个人写档前后对比完整载荷，扣除允许新增的首胜键和结局标记后逐字一致。原始合成档只在本机临时目录。此处实测同进程双端，操作来自 E2 的 RaidPilot 和输入指令。实体双机、真人、最终场景口、跨进程强停或断电、J27/J28/G10/J44 同版及延迟矩阵留后续。
- [222 项输入](evidence/inputs.sha256) `85015c735e52742e6f6fff19d9669d409ed4ea622dae3df6930b76f4c7c98c42`；六项运行输出清单 `cd2d38200d6cd4b741d57aced6753ff6ec65d744ab287d23260d1b57a66cbcf8`；[15 项包清单](evidence.sha256) `4c675937c2447cdd2ab5da9c5921d8bc1db9bd5740a47cecc5aed9168b0c64e0`。原 P19 E2 输入锁 `147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438`；局号和 TCP 序号每次重跑可变。

回退：丢弃私有接线副本，从 J26 五目录另起；如需回到 E2 基线，重新套一次 `Seats.patch`，不含本增量和下游改动。档案和原房主未确认凭据整套保留；没有真实档迁移。`D:/dnf master@0ae590c`，仅写本包和个人临时目录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
