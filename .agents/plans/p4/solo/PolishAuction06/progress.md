# 拍卖行第六版

基于 `PolishJoin05` 的 `da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15`，唯一改稿 `overlay/Assets/Campaign/Runtime/Features/Market/M4Game.AuctionView.cs`，SHA-256 `e3f8da05e53db80192f43c9d0876eb10728c2667c1b5870f63221bf15b99d2c4`。依赖 `PolishGold06` 的 `GoldText` 与 `PolishShop06` 的 `ShopShade()`；向商店组的 `TownAtlas.cs` 提供 `AuctionDialogOpen`。

参考 [韩服官方拍卖行指南](https://df.nexon.com/guide?no=1285) 中[叠加物品选数量的界面](https://bbscdn.df.nexon.com/data6/commu/202010/125138_5f87c74abde6d.png)及[国际服官方 Trading and Auction Hall](https://www.dfoneople.com/gameinfo/guide/Advanced-Game-Information/Advanced-Game-System) 中的[一览行与购买确认](https://static.dfoneople.com/publish/bbs_data_st1_neople/images/pds/a52cd2d178/image.png)。仅取列表比价、点选后调整数量与核对的交互原则，保留暮铃镇原有物品、商会供货与寄售系统、三套城镇外观。

- 浏览：五行全宽，列示物品、卖家、数量、单价和整组价格；上/下选行，左/右切页签；没有报价、数量控件或右侧详情。点击或按交互键（默认 Z）才创建报价，禁售行只说明原因。
- 弹窗：买入可调数量，寄售上/下切数量或单价，左/右调值；鼠标有 ±、最大、商会价。整单撤回不显示数量步进。显示总价、买后余额或成交提示；再次 Z 或点击确认提交同一份报价。Esc 或取消丢弃报价，回到原选中行。背景控件禁用；双击确认区由统一遮罩拦截，货单变化撤销报价。交易域检查、回滚、限额、撤单、NPC 供货及局域网接口沿用原有逻辑。
- 金额：`GoldText.Format` 统一千分位和面额；寄售步长显示 100。仅同步按钮挤占空间且余额超过 16 字符时用 `Short`，交易后余额总是精确值。顶部余额靠右；按最终字号测宽，图标与文字之间留 8px。
- 鼠标坐标均为冒险册内局部，转实机 1280×720 时加 `(314,132)`。页签 `(61,24)`、`(174,24)`、`(307,24)`；第 i 行 `(450,116+54*i)`（0 起）；前后翻页 `(323,380)`、`(577,380)`；数量减/加/最大 x=319/509/611，y=179；寄售单价 y=226；取消 `(326,350)`，确认 `(574,350)`。

初版预演：`.agents/tmp/polish-market06/preview-os7nfr7u/1304-AUCTION.png` 及 `2203-REPRICE.png`，可见全宽市场、二份矿石单价 1,000 金币总价 2,000。后续已将弹窗头部与桂婆婆商店统一，修正顶部余额图标距离。完整实机视频和鼠标回归由 `market_new` 与 `trade_qa` 独立执行，联调冻结由 `join_six` 负责。

终稿联合编译：第五版 + 本组 + 商店组 + GoldText，270 份 C# 的 Player 编译通过，日志空（无错误或警告），报告 `.agents/tmp/polish-auction06/final-n1cxs_kv/report.json`。首稿收到 `market_new` 的键盘预演通过消息（2,838 帧）；该预演未覆盖终稿图标和遮罩。
