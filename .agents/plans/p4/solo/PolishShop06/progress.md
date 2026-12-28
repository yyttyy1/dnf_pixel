# 第六版 · 桂婆婆商店

基线为 `PolishJoin05` 完整工程。仅叠加 `overlay/Assets/Campaign/Runtime/` 下的 `Features/Market/ShopHud.cs`、`Features/Market/DigitShopHud.cs`、`Adventure/TownAtlas.cs`。交易报价、背包、扣款、随机算法和存档沿用原有实现。与 `PolishAuction06` 的 `AuctionDialogOpen`、`PolishGold06` 的 `GoldText.Format` 和 `PolishMoney06` 的回执一起编译。

买入、卖材料和卖装备共用三列九格，图标、名称、价格、余额和余量同屏。移除右侧常驻详情栏；鼠标悬停只变更视觉焦点，单击或 Z 打开数量及确认窗。左右减加，上下最大/一份，Z 确认，Esc 取消；X 切换货架。数量变化先撤销原报价，再重新报价进入核对，仅确认提交。保护装备、售罄与余额不足显示原因。确认期间停用商品格、页签、父页菜单与返回按钮；商品格与确认按钮在垂直方向不重叠，礼包及拍卖弹窗拦截确认区双击。

随机道具货架为六套数字预览加一行礼包。点击礼包或按 C 才打开抽取确认，展示未拥有候选及各自概率；不重复，不自动启用。沿用方向键预览、Z 启用、角色页 P → X 入口。金额统一用 `GoldText.Format`；账本值不在界面修改。

1280×720 屏幕交互中心：货物 `(470 + 294c, 286 + 70r)`；数量 −/+/最大 `(633,311)`、`(823,311)`、`(925,311)`；取消 `(640,482)`、确认 `(888,482)`。数字卡 `(470 + 294c,303 + 100r)`，礼包行 `(764,495)`。

2026-12-28 核验：`polish-join06/preview-mt62jk9f` 联编 270 份 C#，exit 0；最终 ShopHud 摘要 `c4957a9c0274caf7242052195aacf5cb783d51d9c671fa99bb81f8d034b57ebf`。`polish-market06/preview-os7nfr7u` 的 `0120-SHOP.png`、`0307-CHECKOUT.png`、`0593-GEAR.png`、`0669-DESIGNS.png` 已目测，预演版本与定稿差异为首开时不让静止的鼠标抢键盘焦点。`polish-market06/mouse/probe-wmq6a3hq/actions.jsonl` 预演：悬停未打开，点格后切左右栏/返回无穿透，数量加减、最大与上限通过，两种取消未扣款；买两矿后账本 540→492、矿 12→14，礼包取消未扣，确认后 492→472。这些为隔离角色预演，正式包复测见录制组。
