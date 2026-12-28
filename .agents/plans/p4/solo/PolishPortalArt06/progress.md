# 南门 · 第六版

用户要求收敛后，交付为浅青色贴地椭圆。已放弃第一、二稿的竖拱、金边、宝石、星点和喷光。新门只以三秒周期缓慢调亮和调暗，亮边不内缩也不扩张，能透出路面。图像按需生成一次，点采样，屏外跳过，随城镇画布释放。

独占 `overlay/Assets/Campaign/Runtime/Adventure/TownCanvas.cs` 两个插入点，另增 `TownPortal.cs` 与 `.meta`。只在正在行走的城镇层绘制，位于地标之后、角色与居民及其脚影之前，不绘制文字，不动 `south_ring`、地图预览、交互与存档。逻辑组 `PolishPortal06/TownWalkV02` 提供 `GateX/Y = 720/764`、`GateRadiusX/Y = 46/18`；同组移除旧箭头。修改后出生 `(720,716)` 时，1280 × 720 街道中光圈中心为 `(640,520)`，人物脚点为 `(640,424)`。

`TownCanvas.cs` / `TownPortal.cs` / `TownPortal.cs.meta` 的 SHA-256 依次为 `473abf3a01b0f6dfc85520023bb1b8ed8e25724efba464ce8fa8e0196e6be96a`、`97a5f6a5eb6377d021d041f8ed6e657ae8f206c0d1a6580ce859aad30d90d3fe`、`334acb46db73c79aef755557168e3bd51fdb2532585ef149db29d48f90235032`。

离线检查：`.agents/tmp/polish-portalart06/check_simple.py` 编译最终绘制 C# 主体并合成原始城景底图。0/0.75/1.5/2.25/3 秒五帧的非空边界一致，首尾字节一致；`final716/card.png` 为白昼与灯夜、出生/走近/踩入三站位，`final716/base.png`、`final716/style_lantern.png` 为出生全图，均非实机。`.agents/tmp/polish-join06/preview-ost2kvxt/report.json` 已含浅青圈，272 份源码联编通过，日志为空。实机预演 `.agents/tmp/polish-qa06/preview-6i674i14/fresh-approach.png` 和 `fresh-cancel-after.png` 可见底栏、人物及光圈不互挡。对应预演用较早出生位 648，走近时画面与新出生位置相同，非正式发行版验证。
