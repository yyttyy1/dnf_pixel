# 双人寄售 · 2026-12-27 上海

仅供后续本体合流。基线为 Hub `sword-revtwq0e/Project`，清单 `c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6`，1,557 件。增量只含本目录 `Runtime/ExchangeEscrow.cs`、`ExchangeSeat.cs`、`ExchangeWire.cs` 及安装时生成的 `.meta`，放到 `Assets/Campaign/Runtime/Features/Market/`，沿用冻结版的 TradePair、Ledger、AuctionBook、MarketMailBox、LanPeer。没有改共享文件或默认开关。

**房主接线**：使用 `ProgressionService.TradePair.Create/Open` 的独立 `.duo` 双人档，固定两名角色 ID 和顺序。以 `new ExchangeSeat(pair, pair.Left)`、`new ExchangeSeat(pair, pair.Right)` 分配席位。房主本地可用 `seat.Open(out reason)`、`new AuctionBook(seat.Service, seat)`、原 `Post/Buy/Cancel → AuctionBook.Confirm`；邮箱照旧用 `MarketMailBox.Claim → MarketLedger.Commit`。`M4Game.BindAuction(seat)` 只接受 `game.Service` 与席位同一对象；解绑传 `null`。当前单机入口仍由名册生成角色，正式多人入口需要由房间层创建匹配的角色服务后调用绑定，不会接管单机存档。

**回环接线**：房间层把已分配连接的 `AX1:` 帧交给对应 `seat.Reply(frame, out reply)`，成功后原连接 `Send(reply)`。客端 `new ExchangeGuest()` → `Retry(connection)` 请求货架 → 收 `AR1:` 调 `Receive(frame)`；只展示返回的 `Cards`。核对后 `Confirm(card, count, unit)`，保留 `Pending`，再 `Retry`。寄售单价为 1 至 `MaxPrice`；购买按展示单价、撤单整单返还，领取卡的 `Unit` 是整笔金币。断线保留对象，或 `new ExchangeGuest(pending)` 恢复，再发同一帧。每席只允许一笔待答；完全相同的最近成功请求返回原回单，更早的请求或旧报价拒绝。未匹配的帧不应用，不能按请求中自报的玩家名改派席位。

**结算**：托管材料在挂单时扣除，存在卖方 `MarketBook.Exchange`，不进入单机商会寄售队列。买入按当前章节、可用余额、价格、余量复核，按左/右固定顺序锁服务，`TradePair.Settle` 一次替换买卖双方完整档；按实际买入量扣货、扣款，卖家先收零手续费成交邮件、领取时才加金币。抢购和撤单需同一版货单，分批买后的撤单只退余量。NPC 沿用冻结货位和原报价，无收款人。直交易使用独立的报价和锁定状态。

**复验**：在 `D:/dnf` 运行 `python -B -X utf8 .agents/plans/p4/game/Exchange/check.py`，只在 `.agents/tmp/p4-game-exchange/` 新建目录，复制冻结基线、检查清单、离线合编、用三次独立进程和两份合成双人档测试、另建回退副本。回退只从候选剔除 `delta.sha256` 六项并校对原清单。保留双人档，已有未结托管应先撤单或按本版重新接入，不要降级写档。

**实测证据**：`.agents/tmp/p4-game-exchange/run-y5mwy17y/` 下 `Project/`、`report.json`、`offline/compiler.log`、`tests.log`、`candidate.sha256`、`delta.sha256`、`rollback.sha256`。候选 1,563 件，摘要 `81cde373b69f6ae45ad0ae10d5006eda3433705ee7b58d06ac49a425402b9576`；增量 6 件，摘要 `a45d8d2c84e884efa54b51b08613ccb7dae12a772fed8d7b4acaaafa0b30a8d3`；793 个 GUID 无重号。四程序集离线联编分别为 1 / 252 / 49 / 10 件，通过，仅原 M4Game 和 M2AdventureHud 共 4 条 CS0169。回退副本 1,557 件，摘要与冻结输入完全相同。

`tests.log` 摘要 `ec9265013c3597b5a50c038fc0aa856bd8b2c1a7e4b7850a50c17924bf08fe6d`。三进程 25 + 41 + 11 = 77 项通过，`127.0.0.1` 实际 TCP 收到 9 次请求。剑士 30 矿挂牌 5，召唤师花 18 买 2，故意在写盘后断开、丢弃回复。新进程重载双方档再发原单，文件逐字不变，卖家领取 18、撤回余 3，持有 28 矿。反向买 4 木料 32 金币，召唤师单领后金币 214，再向 NPC 花 16，余 198；剑士余 86，双方各一封已领邮件。另验写锁、旧房主与跨档请求、章节储备、战斗、缺款和换轮。两个并发购买请求与一次撤单共抢同一件，完整候选为撤单成功；同源独立复验 `run-h1egavfk/tests.log` 为购买成功，均只一方胜出，重读档案后物品与资金守恒。三次首章胜利后低价挂单仍存，未被商会收走。

未启 Unity、Player、真人或两台实体设备；未改包、根工程、冻结目录和玩家档。本体合流仍须接房间席位、客端界面和断线重连生命周期。Git `master`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅记在此。
