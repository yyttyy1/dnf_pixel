# 伤害数字 · 角色入口与战斗接入

2026-12-28，基线为 `.agents/tmp/polish-build/run-polish01/Project`，只提交 `overlay/Assets/Campaign/Runtime/Features` 内两件变更给 `join_three`。原始工程和真实存档不变。

- `Market/CharacterView.cs`：城镇默认 `P` → `X`（随普通攻击改键）或点击角色页右上方「伤害数字」（1280×720 中心 1128,185），走 `SetAtlas(AtlasPage.HubShop)`，成功切页后 `OpenDigitShop(true)`。由商店统一处理预览、换装、购买、关闭与返回角色页。避免显示第二份面板或缓存角色状态。
- `report/ReportHud.cs`：当存在伤害数字时，按 `DigitStyles.Current(game.P)` 取角色选用项；将 `style` 和既有 `theme` 分开传给 `ArtDigits.Draw`。继续使用同一 `HalfWidth` 避让逻辑及跳字时钟。

已回读与原件的差异，校对 `TownHub` 的生命周期、`TownAtlas.SetAtlas` 与 `TownFrames.Button` 接口。数字、商城、存档三项依赖由其他组交付。联合编译与首战/商城实拍分别以合流、采集组记录为准。
