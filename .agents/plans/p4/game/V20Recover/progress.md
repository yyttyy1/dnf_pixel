# V20Recover · 胜局跨进程补领 · 2026-12-27 上海

`D:/dnf`，仅合成档。接 [V20Budget](../V20Budget/progress.md) 的远征与回响来源、[V20Workshop](../V20Workshop/progress.md) 同款 P102 样品库及 P103 换砂。只在隔离的 .NET 8 开发测试程序集编译；无正式护石、掉落、技能改段、配置或 v6 档案字段变更。未签 J35、D1-Check 或后续门槛。

根目录执行 `python -B -X utf8 .agents/plans/p4/game/V20Recover/run.py`。可用 `--project` 指定同指纹还原树；`--write` 仅用于核准输入后刷新证据。沿用 [Budget 取材脚本](../V20Budget/run.py)，入口先核 V15/Fix 清单 `b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253` 及全部 1,915 件，锁定预算包 25 项输入。仅使用本地 .NET 8 SDK 与托管引用，运行于 `.agents/tmp/p4-game-v20recover/run-*/`，每阶段由 Python 等上一进程退出后新开 CLR；`process.tsv` 记本轮 PID、各阶段断言数，原票仅留该目录。无 Unity、Player、真实双机或真人实测。

## 私有接线与回退

1. [run.py](run.py) 将 [Runtime](Runtime) 和 P101 WinSource、V20Budget EchoRecovery、P54 Budget/Conversion、P102 放入同一开发测试程序集；验证另用 P103、V20Budget HostShare 和现有录入夹具。两个私有插入点：`ExpeditionSession.RecordBoth` 在 `CommitPair` 前调用 `StageSamplePair()`；`Campaign.PayEcho` 在新 `Record` 前调用已绑定的 `SampleRecipient.StageEcho()`。关闭 `V20_RECOVER_SAMPLES` 或 `DEVELOPMENT_BUILD` 即移除接线；彻底撤销只需丢弃本轮副本。没有修改上游、根工程、成品、真实目录或 Git。
2. [SampleJournal](Runtime/SampleJournal.cs) 只接受有隔离标记的本轮 `Synthetic`。显式 `Open(...,true)`，默认关闭。每次胜局用一次完整写入、验读、原子改名保存局号、原种子和固定席，已有记录须逐字一致。双人还必须有原房主 `ExpeditionLedger` 的同席未领票；仅模拟记录不放行。单人回响保留原档、待领、到账三个状态的摘要和真实胜局参数，冷启只对相应状态执行原 `Record`、`Confirm` 或补样品。单人终局用 `EnterTrial → ConfirmTrial` 绑定同次入场。
3. [Recipient](Runtime/Recipient.cs) 在名册写锁内重查选角、角色路径、职业和 `expedition.id`。大厅按 `Carry → ExpeditionSettlement.Resume/TryConfirm → SampleBudget.Apply → ExpeditionView.Recover`；投影写失败或未确认不发 ACK。[SampleBudget](Runtime/SampleBudget.cs) 按顺序重演 P54 并核原种子与派生种子，`P102.StoneStore.Transact` 同笔提交凭据、进度和新样品。重演不覆盖既有库存、砂、两套预设和转换记录。写锁下 P102 可能返回空快照，必须先查读取状态，不能据此重算未领列表。

## 实测

`master@e4fd40ef328a` 读数，输入以 Fix 指纹为准。`run-uaifvrzt` 双组合各 351 源，只有父本三项 CS0169，关闭组合无 `Recipient`、未建合成目录。开启组合 19 个独立进程、352 个 `Cold.Need` 断言，全部通过。每次比较 36 项输入和 46 行数据，PID 仅保留当次快照。

| 证据 | SHA-256 |
| --- | --- |
| [inputs.sha256](inputs.sha256) | `713a319d5e8ca8e18817f4562aba73281b378f9f86159989f0b26c53a3d0955b` |
| [trace.tsv](trace.tsv) | `9f91692292c3bb09c4d23f0487dae045129099cde60e9dd061132eaf9ed45086` |
| [process.tsv](process.tsv)（阶段、PID、断言数） | `e96c08fa33727b49906c40e81d52f8ef00f3f3e24a641cab85c62d2452dae204` |

- [Cold](Cold.cs)：两份名册各有剑士和召唤师，分别选剑士、召唤师。原档世界种子 101、锻造盐 19，回响从 0 开始，首胜分别在 `Record` 后、前退出；冷启遇角色档锁保持待领，解除后原档到账，样品锁下 0 份，下一进程补 1 份。后续四场用正常 `PayEcho`。五份时实打雾渡与单席镜厅，库存文件字节不变。未当选角色每次抽查均无库存文件、零修订、零份。独立世界种子 100、103 分别在第 4、5 次回响提前出件，房间锁和写锁下留在 3、4 份。该序列与混入终局的 P101 向量不同。
- [Pair](Pair.cs)：本机 `127.0.0.1` 实打两次，固定席 0、1 依次为房主。原战斗种子 301、302；重开大厅刻意传 999，仍逐席核对原战斗种子、派生种子和原票。每局依次占用模拟记录、原票写锁，解锁出票后断开退出；重开查错席 ACK、选角切换、个人写锁，房主席写入未 ACK 再断；下一进程房主席补 ACK，客席写入未 ACK 又断；最后进程补客席 ACK，再对每席重复 ACK 两次。两席均为 5 → 6（进度 0、1 件）→ 7（进度 1、1 件），原首胜键仅 1 条。P103 换砂后单人终局再战，退出再进为 8 份、进度 2、0 件、1 砂，旧样品未复生。

边界：测试为明确断点正常退出、冷启，非机器掉电或磁盘损毁。双席同机读取原房主账本，未扩 E2 协议；验证的是断开后大厅补领，未挂入正式 UI 或常规实时 ACK。原档、房主记录、样品库之间靠可重试顺序恢复，不承诺跨文件原子性。单席冷启先补领再继续游戏，摘要不符或多笔未结拒领。未测单人首次结局在写原档前异常退出；本轮首胜由双席取得。token 用量或压缩阈值不可读取，无法精确判断 90%；本页为独占区阶段交接。
