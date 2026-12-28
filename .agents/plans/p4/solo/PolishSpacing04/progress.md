# 六套伤害字 · 负字距定稿

2026-12-28，仅替换 `PolishJoin03` 的 `overlay/Assets/Campaign/Runtime/Features/report/ArtDigits.cs`，SHA-256 `654df16e3b772cd56e1079b8332da9ece690252bc5c47d6cf5c9dbaed6aaa617`。合流组与对照图组已收到定稿。

- 12 × 18 的字面不缩小。原普通/破势步进 14/17，现改为 `RoundToInt(11f * size / 16)`，静止步进 11/13，峰值 13/15。`Span`、`HalfWidth`、战斗位置与商城 `Preview` 共用同一 `Advance`。
- 保留描边、字面分层与原 240 × 1152 图集。烘焙时将每行首笔左侧的 1px 描边同时写到前景色行，右字覆盖左字时保留分界。每个字符依然只绘制两次，无每帧重新采样或新贴图。
- 使用 Unity Roslyn 编译本版 `ArtDigits.cs`、第三版 `ArtDigitForms.cs` 与 `PolishDigitCard/Sample.cs` 记录绘制命令及 RGBA，再用 Pillow 最近邻复现。六款 × `size` 16–22 × `00` 至 `99` 共 4200 组：以各款描边色剔除挡边后，将左字每个非空行减去下一字前景（含挡边）覆盖区域，所有行仍有可见字面。细笔画压力最大是霜棱 78 在 18 号，左侧 7 仍保留约三分之二字面。
- 本地 `D:/dnf/.agents/tmp/polish-spacing04/quick.png` 放大检查 `110088`、`62`、`230`、`1286`、`−48`、`<1`、`0123456789`。炽锋的 `<` 最下端一处装饰尖点被 1 的前景压住，符号本体清晰，与预览组核对后保留。此图为 C# 采样，实机以正式构建录制为准。
