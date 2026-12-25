Handed over at min 8 of 9 (90 %), CAPTURE NOW. Open: none.

# I1 · 上衣 v02 复选 · 2026-12-25（上海）

[原框新旧对照](checks/compare.png) · [原尺寸](checks/native.png) · [原尺寸灰度](checks/gray.png) · [清单](manifest.csv) · [检查记录](checks/report.json)

**待用户复选，未接入。** 20:15–20:23，按[上衣重设计反馈](../../../../../plans/selections/items/progress.md)自空白点阵绘制两件，取 H11 霜蓝阔袖的形体与米白包边、U1.1 井底和 v01 品质框。只读旧件及品质框摘要与原清单相符，未改角色、数值、选稿回执或旧包。首行仅是 pixelcore 本地 UI 检查的交接记录。

| 物品 | Item.Id / 透明图 | 旧框 | 改稿 |
|---|---|---|---|
| 山行短衣 | [scout_jacket](png/scout_jacket.png) | common | 霜蓝阔袖，米白交领顺着斜襟落到腰扣，朱赭带尾斜压衣摆。|
| 灰铸胸甲 | [ashguard_mail](png/ashguard_mail.png) | rare | 暖衬领与折面双肩，亮钢胸脊接 V 形铜边，窄腰下分出覆片。|

- 两张 24×24 RGBA 均为 0/255 透明度，边界 `[1,1,23,23)`，不透明像素 371 / 368。贴入旧 32² 框 `(4,4)`，中央无遮挡；沿用同一井底 `#1A2036`，放大仅用最近邻。原尺寸图每行依次为装框旧、新和去框旧、新。1×、2×、6× 及灰度已目视复看。去框后两件新稿蒙版相差 65 格，Pillow L 亮度差 ≥32 的有 239 格。原大看得到短衣交领与甲的宽肩，腰部小扣需放大看；未做人群盲认或 Unity 验证。
- [设计依据](DECISIONS.md) · [手排像素源](source/pixels.py) · [Aseprite 两个独立静帧](source/tops.aseprite)。重开核验两个 ID 标签与全部 RGBA 一致。若手工继续修改 Aseprite 请另存，重建以像素源为准。无外部图案、安装或新费用。
- 工程根目录 `python -B .agents/art/production-v1/I1/rework-v02/tops/source/build.py` 复建分件、Aseprite、检查和清单。现有 Python 3.13、Pillow 13、Aseprite 1.3.18.2，字体仅用于检查图。临时核图在 `.agents/tmp/i1-tops-v02/`。
- `D:/dnf`，master；本组未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界由主会话汇总交接，复选回到原物品聊天。
