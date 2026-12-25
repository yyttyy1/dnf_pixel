# F4 · 铃庭回音

2026-12-25 13:44–14:06 上海，约 22 分钟，新增费用 0。独立原创候选，待主会话审图。未接 Unity，未改正式工程。

[原速](checks/normal.gif) · [四倍慢放](checks/slow.gif) · [九格关键帧](checks/all.png) · [1× 透明件检查](checks/native.png) · [邻帧叠图](checks/onion.png) · [触发及静默条件](TRIGGERS.md)

|1280×720 离线实排|检查点|
|---|---|
|[首通与重进后再通关](checks/clear-reentry.png)|默认新档、三件入袋、升级和重进静默；左边并列抽取关键帧。|
|[制作与材料不足](checks/craft-denied.png)|长剑完成前后库存，另一份库存木料不足，未扣费。|
|[强化成功与失败](checks/enhance-outcomes.png)|同一把旧制短剑 +1 尝试 +2 的两个分支，两侧均扣本次材料。|

设计提示：铃扣舒翼，银星沿框走，青扣合拢，双羽上升；工坊敲出火星、成功聚晶、失败落灰，药盏升汽。留出物品完整剪影，用方向和形状区分结果。拒绝提交只做短括号。无地面拾取、额外交互或新增规则。

## 图件与放置

- [逐帧 PNG](png/) 与 [图集及 Aseprite 风格帧表](sheets/) 仅含无字透明效果。`manifest.json` 的 `base` 是检查用底图，`key` 是从 0 起算的示例帧。GIF 循环仅为对照，9 格并播且末尾额外留空 250 ms；单件一次播放，20 fps，50 ms 每帧，末帧全空，含末帧时长见触发表。
- U1.1 左上原点，源像素 ×2 最近邻。首通 96×52、锚 (48,26)，对准 U1 `bell-clasp` 中心；其余 56×52、锚 (28,26)，对准独立结果位或 I1 槽中心。I1 品质框 32²，其上 (4,4) 放原图 24²。等级与药盏独占空位。标准结果位预留 112×104，首通 192×104，附近留足空白；紧密 8 间距背包格先用独立详情位，不能直接压邻格。文字另绘，焦点圈与提示置顶，特效不接收输入。
- 首通建议依次起播：铃扣 0 ms，首行物品 300 ms，后续行每隔 100 ms，末行后 300 ms 升级。数字和持久消息立即显示。仅是视觉排期，可随界面关闭中止。

## 源与检查

在工程根执行：

```powershell
node .agents/art/production-v1/F4/source/export.mjs
python -B .agents/art/production-v1/F4/source/layout.py
python -B .agents/art/production-v1/F4/source/audit.py
```

`source/echo.mjs` 是手排像素、轨迹与拍表；用仓内 `.agents/skills/pixelfx/engine`（patch-gg，MIT）只读渲染，pixelcore `formats` §7 作独立 UI 层参考。只参考 `ui/achievement`、`ui/coin-collect` 节奏，不使用上游图像或特效配方。Python 3.13 / Pillow 13 调用 `../U1/source/{kit,proof}.py` 九切与排字、`../U1/ui.json` 和 `../I1/png/` 本轮原件。仅检查图使用系统 Microsoft YaHei，许可范围沿用 [U1 说明](../U1/README.md)，不嵌入或分发字体。配置和代码以 master `ffbfc53` 工作区为准，详见触发表和 [输入指纹、逐帧范围与时长](checks/audit.json)。

离线核对：9 条 132 帧；加宽画布 8 px、不同种子重绘一致，边缘留空、物品图心无覆盖、末帧清空；单帧与图集逐帧 RGBA 一致。GIF 1.30 s / 5.20 s。三张结果图的文字框、动效保留位见 [排版记录](checks/layout.json)。未验证 Unity 实机、实际分辨率缩放、事件绑定或玩家感受。仅写 F4，未安装或提交。
