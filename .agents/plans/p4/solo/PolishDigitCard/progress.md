# 六套伤害数字 · 设计预览

2026-12-28 上海，`D:/dnf`。交付 [六套伤害数字.png](六套伤害数字.png)，1604 × 774。以熔金双仪主题演示六款的普通 `62`、破势 `230`、受伤 `−48`，以最近邻放大 3 倍。下方为原尺寸的 `0123456789`、`<1`、`−48`。每组示例之间有至少 22 px 净空，数字内部步进沿用绘制类。图标只用于样张，不进入运行时。

在根目录执行 `python -B -X utf8 .agents/plans/p4/solo/PolishDigitCard/render.py`。使用 Unity 安装目录下的 Roslyn 编译相邻 `PolishDigits03/overlay/` 的 `ArtDigits.cs` 和 `ArtDigitForms.cs`，由 `Sample.cs` 记录颜色图集、绘制位置与采样区域，在 `.agents/tmp/polish-digitcard/` 生成记录并由 Pillow 整数采样排版。这是 C# 离线设计排样，不是 D3D11 截图；不能据此判断实战遮挡与操作感。

检验实际绘制坐标：六套 × 三个 HUD × 十一组文本 × 十个时刻共 1,980 组战斗样本未超出宽度预留。另核对六组商城 2 倍 `1286` 样本。六款字形各有 12 符号，字面图形互不重复；8 种尺寸共检查 6,912 个相邻字符组合，相同行笔画的最小净距为 2 px。该统计不含描边，因为描边先绘制并允许连在一起。已将定稿通知总协调及实录附录组。

| 文件 | SHA-256 |
| --- | --- |
| ArtDigits.cs | `dd0aa2f98763507dd343d47ff8969460e17eeff00f29a1f94c35e9b801b273d6` |
| ArtDigitForms.cs | `87d0a62e6f73fa183222ef91742f1cae280eaf94ae3ca7b32f9697c66bebd9b0` |
| 六套伤害数字.png | `8865d15143bc782da1ac6cc9cfc90ecd38d7392fa9b4c2f9b19401942e9eff51` |

token 用量或压缩阈值不可读取，无法精确判断 90%。阶段交接由总协调统一保存。
