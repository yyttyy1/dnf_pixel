# H8 v02 · 2026-12-25｜X v05 连招前导修订

待看图。新版连招看 [原速](combo.gif) / [四倍慢放](combo-slow.gif) 或 `combo.apng` / `combo-slow.apng`；上排空地 +90，下排贴墙 +14。看改动用 [局部并排](diff.png) 和 [局部慢看](diff.gif)。后者为停格检查，特意把同一时刻的 X 300 与 A 0 分开显示，不是播放时间表。

仅替换普攻前导，来自项目原创 `../../horizontal-draw-v2/action/v05/`，复用上一级完整的 `chase.blend`、26 个 A 姿势、`timing.csv` 和画布。合成中 X 235、249、260、270、285 依序接 A 0；X 300 即 A 0 的切点，不重复停留。两种速度的 APNG 与上版逐帧比较，仅前 5 姿变化，A 26 姿画面和全片时长均相同，`playback.csv` 与上版逐字节一致。详见 `diff.json`。实际参数、工具及约束沿用 [v01 说明](../README.md)。

Blender 5.3.1 双线程重新打开 X v04、X v05 与 A 原件，以 `../check.py` 同一网格配对检查 X 235–300 ms 逐毫秒 66 姿、A 0–16 ms 逐半毫秒 33 姿。旧 X 58 姿右上臂与下颌穿插，新 X 0，A 0；新版接缝两侧全程双掌接柄。X 300 对 A 0，握点/掌/腕最大投影差 0.00002133 px，脚部 0.00001538 px，鞋底高度差 0.00001145，最大关节差 0.04471（右肩）。读回、指纹及旧缺陷见 `join.json`。只验证这个名义切点；未在 Unity 验实机输入，也未画清稿。

本目录重建，无新增费用，约 14 秒：

```powershell
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P join.py
python -B replay.py
```

token 用量或压缩阈值不可读取，无法精确判断 90%；全局交接由主会话维护。
