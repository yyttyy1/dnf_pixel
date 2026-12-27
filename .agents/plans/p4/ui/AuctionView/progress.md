# 拍卖行 · 2026-12-27

Auction 与 Ledger 后合入 `Runtime/M4Game.AuctionView.cs`，Hub 调 `OpenAuction`，O 或冒险册进入。展示本轮货架、商品、个人寄售及撤回；核对报价，交 `AuctionBook.Confirm` 提交。单机不注入其他玩家成交。

`sword-revtwq0e` 的 Campaign 离线编译通过。实包待验购买、寄售和撤回、换轮与失效报价；多人互购另验。接入、清单和整包回退见 [Hub](../Hub/progress.md)。
