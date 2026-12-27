# Ledger · 2026-12-27 · J34 离线 PASS

Hub 接入：在 J34 → Entry 的隔离副本应用一次 [Ledger.patch](Ledger.patch)，再把 Ledger 4、[Economy](../Economy/progress.md) 1、[Auction](../Auction/progress.md) 3 份 `Runtime/*.cs` 和 `Mail/Runtime/MarketMailBox.cs` 一同放入 `Assets/Campaign/Runtime/Features/Market/`。接口见 [interfaces.md](interfaces.md)。本次未改冻结源码。

从工程根执行 `python -B -X utf8 .agents/plans/p4/ui/Ledger/check.py`。J34 业务层 232 份源码编译成功（原 M4Game 3 条 CS0169）；准备 104 项、独立进程重开 6 项通过。剑士与召唤师各用合成档：v6 的 10 次胜利映射至轮次索引 3，保留 230 金币和 `.v6.original`，首次购木料写 v7 后余 210。拒绝缺账本、非法席位及未知字段。验证跨会话旧报价、预设和制作引用保护、写锁失败无扣损及重试。成交邮件领取后主备一致；故意损坏主档，按 `RecoveredBackup` 读出的完整档与领取后快照一致，18 金币已领状态保留。

本地证据：`.agents/tmp/p4-ui-ledger/run-kos5fd53/` 下 `PASS.txt`、`evidence.sha256`（31 项，清单 SHA256 `cee7aec35a985847517e092f007f77c89cb5860075cfdcbda8836371133a5478`）。回退时按 Hub 安装逆序撤出新增文件并逆贴补丁；本次在副本对 `Ledger.patch` 逆贴后 220 份原源码哈希一致。代码回退不降级 v7 存档。未验 v0–5、备份二次同步中断、全界面实包及多人。
