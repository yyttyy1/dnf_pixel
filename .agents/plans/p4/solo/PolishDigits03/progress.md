# 暮铃镇 · 六套伤害数字

2026-12-28 上海。基于 [紧凑版](../PolishDigits02/overlay/Assets/Campaign/Runtime/Features/report/ArtDigits.cs) 和 [玩家偏好研究](../PolishDigitRef/README.md) 的独立改稿。只借鉴冷暖层次、尖角、反光与留白的表现手法，未导入参考游戏图像、字体或特效。字表和处理方式均在 `overlay/Assets/Campaign/Runtime/Features/report/` 内，交 `join_three` 合流，未经用户选稿。

| 序号 | 名字 | 轮廓与上色 |
| --- | --- | --- |
| 0 | 晷刻 | 原手绘 6×9 前倾、珐琅倒角，随三套 HUD 换色 |
| 1 | 霜棱 | 青白分段，深蓝折面，端点短高光 |
| 2 | 星裂 | 紫靛切角，斜向反光与细暗带 |
| 3 | 炽锋 | 暖铜金刃，扭转端点，破势提亮 |
| 4 | 珠露 | 圆肩收笔，梅红反光，浅粉弧面 |
| 5 | 街机 | 直立台阶字形，黄绿两阶色块 |

`ArtDigitForms.cs` 记录五套额外字形完整 12×18 像素字面，每套含 0 到 9、负号及小于号。`ArtDigits.cs` 的 `Draw(p,theme,rise,style)` 和 `Preview(rect,style,theme,text,heavy,hurt)` 共享同一张点采样图集及逐层绘制流程。受伤用红色和负号，保留各自笔画；普通和破势常态的步进各为 14、17 px，字号和弹出不变。非法编号回落晷刻。图集仅首次使用时生成，沿用原有释放调用。

从项目根运行 `python -B -X utf8 .agents/tmp/polish-digits03/qa.py` 使用 Unity 自带 Mono 实编绘制类、替身截取贴图坐标。72 枚遮罩各异，默认八行图集与二版逐字节相同；2,496 组绘制状态、19,344 次绘制坐标均在留位或预览框内，包含三种战斗界面、受击、普通、破势、非法索引回退。`.agents/tmp/polish-digits03/check.png` 为离线轮廓检查。合流组已回报联合编译通过。实际商城和战斗表现另由 Win64 组核验。

最终 SHA-256：`ArtDigits.cs` = `dd0aa2f98763507dd343d47ff8969460e17eeff00f29a1f94c35e9b801b273d6`，`ArtDigitForms.cs` = `87d0a62e6f73fa183222ef91742f1cae280eaf94ae3ca7b32f9697c66bebd9b0`，`ArtDigitForms.cs.meta` = `65b5301aec493b9018b9f51f8bc4c8e77428f841796d619f9500ae59e5ee3de5`。token 用量或压缩阈值不可读取，无法精确判断 90%；项目阶段交接由主会话汇总。
