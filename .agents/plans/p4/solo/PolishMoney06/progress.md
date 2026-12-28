# 第六版 · 金币展示

本组独占 `overlay/Assets/Campaign/Runtime/` 下 19 件。基于 `.agents/tmp/polish-join05/freeze-bdjv0ulr/Project/`，依赖 `PolishGold06` 提供的 `DnfPixel.Progression.GoldText`。账本单位保持不变，界面乘 100 并加千位分隔符。三套城镇窄栏及交易列表只在达到百万后缩写；角色页、报价、交易确认、付款和领取金额显示精确值。交易加减显示 ±100 与 ±1,000；材料数量仍用原步长。发奖和扣费保留原调用，只格式化其实际返回值。

- 场景与角色：`Adventure/{TownStreetHud,TownCrestHud,TownPaperHud,CampaignHud}.cs`，`Features/{roster/RosterHud,saves/SavesHud,Market/CharacterView}.cs`。
- 进度与加工：`Progression/{ChapterClaims,DigitStyles}.cs`，`Adventure/{EchoCampaign,WeaponForgePage}.cs`，`Features/forge/ForgePage.cs`。
- 集市与交易：`Features/Market/{ShopCounter,AuctionBook,BagIndex,BagMarketLinks,SalvageBench,M4Game.Mail,M4Game.Trade}.cs`。

已通知合流组。`CampaignHud.cs` 的 `SingleGatePrompt` 旧余额行随 `PolishTravel06` 的该方法整体删除，不能在合流后保留旧值。商店、数字商店、拍卖和结算主界面分别由所属组接入。收据保留 `金币 +6,000`、` · 金币 +8,000` 字样，供结算组按原分隔符提取。

验证：`.agents/tmp/polish-money06/tmp8dyyffty/report.json` 记载第 5 版 269 份基础源代码、Gold 3 件与本组 19 件叠加后 270 份 C# 联编通过，日志为空。未格式化候选一处为约定由传送组删掉的旧提示，另一处为交易撤回按钮向构造函数传递原始数值（非显示）。以系统微软雅黑和黑体做字宽离线检查，修正铜铃青釉 74→80 px、交易 ±1,000 按钮文字可用宽至 60 px。该检查不能替代 Unity 实拍。未触及真实存档、父本、旧冻结版或巡检。
