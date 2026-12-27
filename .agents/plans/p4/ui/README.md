# 暮铃镇 · 界面接入单（2026-12-27）

目标：本次 Windows 剑士单机包同时交付 NPC 商店、拍卖行、玩家交易、战后结算、分解机、玩家信息、道具详情、任务面板、任务引路、邮箱，以及原貌、樱花春庭、雾港水城、雪松炉街、灯火夜市的城镇切换。下表为模块接口，当前负责人以 [巡检总单](../dispatch.md) 首节为准。

拍卖行内玩家、NPC 都能上架，按卖家区分结算。玩家卖出：金币以成交邮件发到卖家邮箱，只能领取一次；NPC 卖出：金币直接回收，无收款角色和邮件。玩家成交默认不额外扣税。每三场有效胜利换一轮，目标 6/7/8 条概率 25%/50%/25%，NPC 只补真实挂单空位。玩家货不挤掉、不随轮刷新，已售不重补，撤挂或重开不能刷货。稀有每轮 10% 且至多一件，不出任务唯一物。多人真实互购另验。

## 独占范围与公共提示词

D:/dnf。按 AGENTS 和本页任务行独立实装。代号 `Name` 仅写 `.agents/plans/p4/ui/Name/` 和 `.agents/tmp/p4-ui-name/`（小写）。上游只读：`.agents/tmp/p4-prep-p74/joined/prepared/Project` 仅作接口开发，正式迁到 J34 新本；剑士入口以 `solo/WinSword/Entry/` 为准。本人交 `Runtime/` 下唯一命名 C#（放至 `Assets/Campaign/Runtime/Features/Market/`），需要改旧文件则只提供可重放的相对增量和回退，明确锚点供 Hub 串接。没有对应依赖先做自己的实体，及时互发接口。只用原项目或原创内容、离线编译、本地合成档；不动共享文档、根工程、他包和玩家档，不开 Unity/Player，不外联、提交、转派、巡检或回执。完成发龙及 Hub，写短 `progress.md`，含接入顺序、证据、未验和回退。勿把模拟结果当实机。

新页用 `DnfPixel.Adventure` 的 `public sealed partial class M4Game`，入口 `void DrawXxx(Rect area)`，Hub 已 BeginGroup，局部 900×450；字段和辅助函数按业务前缀隔离。调用方切页离开调 `void CloseXxx()` 清空选择、报价和待确认。沿用工程底色 Ink、标题 Gold、正文 Ivory、数值 Jade，中文可读，状态不能只靠颜色。控件用现有 Panel/Label/Button、GUI 和键位表，选中有反馈，长列表分页，失败给具体原因。涉及钱物先清楚展示数量、净额、余量及锁定原因，再确认一次；不在重绘中改档。所有写操作复用角色级事务，失败无扣损。经济对接项由 Ledger 约定签名，缺任何必须项时明确报阻塞，不在正式包用假数据。

|代号/会话|具体交付和接口|
|---|---|
|Hub / ui_hub|唯一改共享城镇菜单、焦点与入口，给 900×450 新页统一外框与返回、键鼠/暂停隔离；整合各包的安装脚本、离线编译和回退。安装顺序 J34 → Entry → 全 UI，保留手记和玩家交易入口。|
|Ledger / ui_ledger|共用交易和读档一致性：订单、物品、金币和计数一并落盘，保护装备、预设、任务物、唯一物和制作来源；保证角色隔离、向后兼容和失败恢复。尽早约定并通知 Shop、Salvage、Auction、Hub。|
|Economy / ui_economy|核真实掉落与强化开支，统一商店买卖、分解和集市货价、扣费、可交易物清单。给三组可调用的计算代码及模拟，禁止循环套利和必买进度道具。|
|Shop / ui_shop|DrawShop / CloseShop，NPC 商店买卖，按章供货、实物余额、数量试算、库存与确认。|
|Salvage / ui_salvage|DrawSalvage / CloseSalvage，分解机选物、预览产物、锁定原因、确认和结果；禁止引用中的装备。|
|Auction / ui_auction|单机随机货架与玩家寄售规则、上架撤单成交与取回，接 Ledger、Economy，交 AuctionView 接 UI。初版同角色每 3 场有效胜利轮换一次，不靠重启、失败、练习、刷菜单或付费刷新；有剩余金币可花、不抢养成刚需，明确显示 NPC 报价和寄售状态。|
|AuctionView / ui_market|DrawAuction / CloseAuction，随机商品、详情与购买、本人的寄售/撤单、成交结果、下轮条件、费用透明。直接消费 Auction 真实实现。|
|Mail / ui_mail|DrawMail / CloseMail，成交邮件、未读和未领状态、单领及一键领取。按成交和收款人去重，写入失败保留未领。|
|Exchange / ui_exchange|多人拍卖行互购，卖家身份、库存托管、原子下单、抢购/下架冲突与掉线续办，联动通用货架、邮件与钱包；独立于面对面交易。|
|Trade / ui_trade|DrawTrade / CloseTrade，单机可选择真实物品与金币、调整及撤回报价，无对方时明确状态，不扣款交割。双人版本双方锁定、修改重确认、断开取消。|
|Character / ui_character|DrawCharacter / CloseCharacter，玩家信息、职业、成长、实装属性、预设、来源明细。|
|Items / ui_items|DrawItems / CloseItems，背包和材料列表、道具详情、装备比较、来源去向和被引用原因；提供选中实例的公共入口供 Character 等使用。|
|Result / ui_result|专属战后结算布局和操作，接既有 ResultMenu，胜败、待保存、奖励来源、下步、失败重试，禁止二次结算。|
|Journal / ui_journal|现有 P73 手记改为明确的任务面板，可查主线、支线与委托、追踪/取消、完成归档，复用真实任务状态，不新建另一套任务档。|
|Route / ui_route|保留 P73 单目标，给城镇和街区图实际路线与到达提示，覆盖分歧、切图和传送阵；明确目标变化及不可达，不自动行走。|

`sword_build` 独占构建与最终打包，`sword_qa` 只测隔离副本。Hub 不改上游，跨组冲突须回报；不拿旧 J30 开发目录或测试 DLL 出包。
