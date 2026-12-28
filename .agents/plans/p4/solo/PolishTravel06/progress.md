# 南门传送与候钟埠 · 第六版

源：`PolishJoin05` 的 `freeze-bdjv0ulr/Project`，以 `overlay/Assets/Campaign/Runtime/` 提交增量，交 `PolishJoin06` 统一合并。与 `PolishPortal06`（踩入与关闭）、`PolishPortalArt06`（城镇门体）分工。

- `CampaignHud.cs`：单项、多项及无可用路线的南门页统一走 `DrawGateAtlas()`。修复确认、NPC 对话仍使用各自入口。南门关闭中心 `(1060,102)`，出发中心 `(958,520)`；鼠标点路线选中，点主按钮执行。方向键、交互键和暂停键仍使用 `TownInput` 与玩家改键。
- `GateAtlas.cs`：从 `Campaign.cs` / `EchoCampaign.cs` / `TownRumors.cs` 注册的选项读取目的地，实景沿用该角色的战斗场景。四地串联线上标出当前选择和未到地区，按主线交付推进。灰锁行没有交互目标；是否实战通关读取 `clear:`，避免勘察补领经验误计。战斗金币读取 `MarketEconomy.WinGold` 并按 `GoldText.Format` 格式化，经验只在未领时预览。沿用快捷手记、装备、技能、制作、山门条件和五项翻页。
- `QuayHud.cs`：另外保留南街阵、候钟埠、双钟院和四角回响的独立语义，加入现有原创场景画与动态按键。确认和取消中心仍为 `(467.5,428)` 与 `(805.5,428)`。
- `pixelcore` 的层次与对比应用于既有 Unity GUI：地图实景、地面压暗、金色定位针与锁、标题和可操作控件使用分层绘制。按原项目的 1280×720 逻辑画布与 2 像素步进制作。

本组探针 `.agents/tmp/polish-travel06/probe.py` 使用 05 冻结源码 + Gold06 + Travel06，04 同版资源隔离副本，编译 271 件；入口仍是旧触发，仅用于页面图像核验。联合 `preview-ost2kvxt/Project` 由合流组编译 272 份 C#，无警告。含踩入和关闭防反复处理的整体验收由 `qa_six` 负责。未提交 Git，未操作真人档与巡检。token 用量或压缩阈值不可读取，无法精确判断 90%。

首轮隔离探针 `tmpbfck01nd` 校验 137 个 raw 文件和隔离副本，启动 D3D11 后卡在 `Begin MonoManager ReloadAssembly`，`graphics.py` 240 秒超时，未到页、未出图。为减少多实例 IO，交由合流预演做图像验收。
