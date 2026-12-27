# Auction · 2026-12-27 · J34 离线 PASS

Hub 按 [Ledger 接入顺序](../Ledger/progress.md) 合入 Economy、Ledger、MarketMailBox 与本目录 `Runtime/` 三份源码，AuctionView 消费 `AuctionBook.Open`、报价和 `Confirm`。单机 `exchange = null`；角色每 3 场有效胜利换轮。回退时先撤依赖页，再随 Ledger 组合撤出三份源码，无独立补丁。

`python -B -X utf8 .agents/plans/p4/ui/Ledger/check.py` 调用 [AuctionTests.cs](AuctionTests.cs)。400 个种子各 100 轮，6/7/8 席分别 9,736 / 20,177 / 10,087 轮（24.34% / 50.44% / 25.22%）；各章 10,000 轮稀有数 989 / 1,021 / 950 / 1,001，合计 3,961（9.90%）。每轮稀有至多 1 件，验证章节与库存限制、模拟玩家占位 0–9 时 NPC 只补空缺，以及已有玩家稀有时不再补稀有。

两职业合成档实测 NPC 售货直接回收金币，无收款邮件；按商会收购价寄售 2 份暮铁矿石，第三胜写锁失败未结算，重试后卖家收到全额 18 金币邮件，重开不能再领。本地证据：`.agents/tmp/p4-ui-ledger/run-kos5fd53/PASS.txt`、同目录 `evidence.sha256`。未验真实多人互购、撤单交互和实包页面。
