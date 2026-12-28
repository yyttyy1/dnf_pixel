# 六套伤害数字 · 负字距对照

2026-12-28 上海，`D:/dnf`。交付 [六套伤害数字-负字距对照.png](六套伤害数字-负字距对照.png)，1760 × 970，SHA-256 `e928e3c89b26c5c700d87b4417476f82d49ef7a14f06231c7d47e21fd524f0a3`。同一熔金双仪主题，普通步进 14 → 11 像素、破势 17 → 13 像素。每行上方以最近邻放大 3 倍，下方为原大，原字形和字号不变。图中是绘制代码排样，不是实机截图。

在项目根目录执行 `python -B -X utf8 .agents/plans/p4/solo/PolishCard04/render.py`。沿用 PolishDigitCard 的 `Sample.cs` 并扩充到十四种文本，以 Unity 自带 Roslyn 分别编译 `PolishJoin03` 与 `PolishSpacing04` 的 `ArtDigits.cs`，均接 `PolishJoin03/ArtDigitForms.cs`。记录实际绘制顺序、坐标及图集，在 `.agents/tmp/polish-card04/` 生成两版抽样与 `check.json`。源码 SHA-256：

- 第三版 `dd0aa2f98763507dd343d47ff8969460e17eeff00f29a1f94c35e9b801b273d6`。
- 第四版 `654df16e3b772cd56e1079b8332da9ece690252bc5c47d6cf5c9dbaed6aaa617`。
- 字形 `87d0a62e6f73fa183222ef91742f1cae280eaf94ae3ca7b32f9697c66bebd9b0`。

每版六套 × 三个 HUD × 十四组文本 × 十个时刻共 2,520 组战斗绘制及六组商城 `1286` 预览，位置居中且绘制范围未超出预留。对照八种尺寸的 6,912 组相邻字符组合，按原字面覆盖测量有 4,917 组重叠；合入新版前景暗边后，单个前字保留的最小笔画像素比例为 2/3（含符号），固定左字符后的 12 种右字符合成字面仍各异。实战运动中辨读与遮挡以实拍为准。

token 用量或压缩阈值不可读取，无法精确判断 90%。阶段交接由总协调统一保存。
