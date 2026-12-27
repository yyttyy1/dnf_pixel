# V20Budget · 远征计数旁路预演 · 2026-12-27 上海

在 `D:/dnf` 的 V15/Fix 修订副本上实编验证。只计合成角色的模拟份数；正式池默认关。J35 和 D1-Check 未到，本文不签发 G13/J36/J37，不开启实际掉落、改段、物品转换或档案字段。

从根目录执行 `python -B -X utf8 .agents/plans/p4/game/V20Budget/run.py`。可用 `--project .agents/tmp/p4-game-v15/Fix/Project` 指向同指纹的还原副本；`--focus` 仅跑新增用例，不写证据。`--write` 仅供审核输入后重新取证。Python 3、.NET 8 SDK、C# 9，使用本机托管引用，不需启动编辑器或 Player。工作目录、临时目录及合成档均在 `.agents/tmp/p4-game-v20budget/run-*/`，双席只监听 `127.0.0.1`。

## 输入及接线

- 原 [V15 清单](../V15/candidate.sha256) `c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3` 和 [Fix 清单](../V15/Fix/candidate.sha256) `b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253` 各已实核 1,915 件；唯一差异是 `Assets/Campaign/Runtime/MirrorPairEntry.cs`。复跑核两张清单与 Fix 全树，直接读 Fix 的 Runtime、Characters、Campaign.json 和两张夜航通行图。仅私有副本的 P101 测试入口追加用例。V15 `ArchiveFence.ReaderVersion=15`，`SaveEnvelope.CurrentVersion=6`，联机用 `ExpeditionHall.Version=0.9-J30` 及原 E2 规则摘要。
- 单席沿 [P101 WinSource](../../prep/P101/Runtime/WinSource.cs) 的 `SoloRun.Enter → Confirm`。回响按 `echo:<Number>` 和原 `EchoReceipt.Seed`，不看回响片差。单人抹平者按一次真实入场的 `trial:<GUID>`，同场重试保留对象，首胜及再战分别核真实 `TrialGate` 与回镇结果。[EchoRecovery](Runtime/EchoRecovery.cs) 仅凭本轮见到的实际胜局与同档待领对照，调用 `Campaign.Confirm → PayEcho` 后才产出旁路凭据。注入断点时用原 `TryCommitAtomic(p => p.echo.Record(receipt))` 单独写第一步，再重开 Campaign；无本轮观察对象时仅加载旧待领不得追发。
- 双席从 [HostShare](Runtime/HostShare.cs) 读取真实 `ExpeditionSession.RecordBoth` 成功后的 `Settlement`，必须在第一席 ACK 之前取得双方固定席的票、局号及房主原种子。未提交、失败、记录不可读、已部分确认、错席或默认不开关均不读取。[Network](Network.cs) 用 `ExpeditionSeat → ExpeditionView.Claim → TryConfirm → 确认影子账 → ExpeditionView.Confirm`；同局同角色按 `(RunId, PlayerId, stone:share)` 去重。试算种子沿 P101：非回响再混入本局 ID 和玩家/角色键，避免世界种子跨局复用造成固定抽取。随机房间局号和票仅在私有目录复核并重载，不进入可复跑摘要。
- 合入开发旁路时只需在隔离测试程序集引入上述两个 Runtime 源、P101 的 `Runtime/WinSource.cs`、[P54 Runtime](../../prep/P54/Runtime/Budget.cs)（含其类型依赖 Conversion.cs），按 [CheckV15](CheckV15.cs) 与 [Network](Network.cs) 接合成账本。P101 [Projection](../../prep/P101/Projection.cs) 使用 .NET 8 测试环境；不得装入 Player。`synthetic` 必须显式为真，P54 默认 `mockPool=false`，只有测试投影显式打开虚构池。回退停用旁路并舍弃私有运行目录即可，无需回迁 V15。

## 实测与证据

`master@f185b3aafa80` 取证，实际父本由上述 Fix 指纹确定。`run-f73_0uok` 实编 341 个 C# 文件，5,332 项断言通过，仅 M4Game 原有三项 CS0169。新增轨迹与独立 `--focus` 运行 `run-q4cffgn1` 逐字相同；最终完整运行另验每次房主胜局文件读锁期间拒绝取票。输入清单 25 项读回相符，路径相对 `.agents/`。

| 证据 | SHA-256 | 核对内容 |
|---|---|---|
| [inputs.sha256](inputs.sha256) | `c13e0e2e0e76db5834542753af0981a154ece4c973672ad213d835ee12281ab9` | 原版与修订版清单、依赖、旁路和复跑脚本 |
| [vectors.tsv](vectors.tsv) | `ec5a4d069766cf9eb65f31c585c97f94c76fe974ef9aec5670f2594f95f9d6e8` | Fix 实跑的 540 行，与 P101 逐字一致 |
| [live.tsv](live.tsv) | `f9207493bef1813c7d53d00fdebc5f377b1bc5d4067999db1e7ab9c5a5688aca` | 新增 138 行，`paid` 为每席累计模拟份数，`progress` 为本轮进度 |

1. **原向量复验。** 两职满图样四地回响共 24 胜，余片始终 7；单人终局 6 次首胜及 6 次重战。P101 用规则层 `PairRun` 跑 60 场双席胜利；合计 156 笔有效试算、156 次重投零增量、90 次旁路写锁、18 次角色写锁、18 次单席失败、84 次来源拒绝和 18 次无票。复用其跨 2026-12-31 → 2027-01-01 日期标签测试，不调系统时间。种子 104/101/103 分别首次在 4/5/6 份出模拟件；枚举 10,000 对百分位得 2,500 / 1,875 / 5,625 组，条件概率第 4、5 份各 25%，第 6 份必得。禁提前的三队各席 18 胜均在 6、12、18 胜出模拟件。
2. **实际主机与同席混战。** `SS/SM/MM` 各两席、种子 103，先 0 后 1 席作房主。每次先挂机失败，原场重试换局号；两次胜利发 6 个 `FirstWin` 和 6 个 `AlreadyCompleted`，每席仍只有一份原结局凭据。6 胜各在房主记录被锁时、个人领取前、客机 ACK 前短断重连一次，共 18 次，另验票据已写但暂不可读、个人投影写锁、换席及重传。网络为同机回环，未伪造远征出票。随后每席同一回响首次及再胜两次，个人计数 2 → 5；首笔注入 `Record/Grant` 间隔重载和写锁。最后回单人抹平者再战，首胜不重写，计数 6、进度 0、模拟件 1。本组共新增 36 笔有效试算。
3. **5 份时插入支线。** [Sides](Sides.cs) 对六席分别跑 `MistRooms` 船员及引航人（两路）、`LanternRun` 两引车顺序、`MirrorRun` 单席及双席、四个 `Campaign.Hunt`。四传闻解锁条件在合成档预设，实打至纪念入账。双席演武用实际双人规则胜局、隔离镜厅账簿与 `MirrorClaim.Recover`，未启动演武 UI 或演武网络；演武票也交远征结算器实际拒绝。共 48 个个人胜利观察点，旁路进度均为 5、模拟件 0。另有 P101 练习胜利、撤回、章节、登录、错种、错席、未确认和历史记录反例。V15 回响只提供单人入口；没有新增双席回响。

**待验边界。** 原 v6 和原主机票都没有护石字段；旁路账独立，原结局/回响与待领投影之间不具备跨文件原子性。回响断点保留了观察对象，覆盖 Campaign 重开而非进程断电。正式接线必须在同一提交保存胜局、种子和待领，角色事务同笔记份与所得后再 ACK；还要处理房主退出后的跨进程恢复。未做真实双机、真人、发布或正式 D1-Check。无上游、根工程、真档或成品写入。token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占目录阶段记录。
