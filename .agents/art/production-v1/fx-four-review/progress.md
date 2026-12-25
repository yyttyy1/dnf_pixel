# F5–F8 · 现成透明特效复验（2026-12-25 上海）

入口：[四招动图](index.html) · [独立回读](readback-summary.json) · [120 Hz 轨迹](clock.json) · [原关键帧](../fx-four-recovery/overview.png)。本包 `passed:true`。读取同级原包制作的冷银剑光图层，不改原画、不重建原包、不写正式工程。各技能 `atlas.json` 及 `layers/*.png` 继续用原包，**时序以本目录下对应包名的 `timing-anchors.json` 为准**。本目录各包的 `hit.png` / `miss.png` 是透明 APNG 预览，不是分层图。

原 `fx-four-recovery/readback.py` 用 `[w,h]` 与 `{w,h}` 比较，导致 4×4 条尺寸误报，并连带把 configMatch 标成 false。这里显式按宽高核对 PNG、6 列网格与每帧坐标，再核全部 16 个原文件的 SHA-256、RGBA、Alpha 极值、透明留白、锚点和帧边界。103 帧的后景 + 前景与原 atlas 全部字节相同；事件帧三层都有可见内容，收尾清空。F8 后景峰值 253（原稿即如此），其余峰值 255。

旧时序 `freezeStartMs/EndMs` 忽略了前击顿帧，`wallMsIfAllHit` 原值正确。修正全中时旋风第 2 击为 [420,460)，刃风第 2、3 击为 [445,470)、[630,675) ms。若部分落空，只累加先前命中的停顿；`hitSource` 指示哪一次确认点亮当前命中光。受击取消立即清层，脚根镜像；招架起手资格与动作时长分开。全中结果如下：

|包|帧数|有效事件 ms|全中事件 ms|全中 tick / 收招|空挥 / 全中 ms|
|---|---:|---|---|---|---|
|F5 旋风|25|210、390|210、420|26、51 / 83|620 / 690|
|F6 招架|16|100|100|13 / 42|300 / 345|
|F7 天落|26|440|440|53 / 102|760 / 845|
|F8 刃风|36|260、420、580|260、445、630|32、54、76 / 115|860 / 955|

工程根运行 `python -B .agents/art/production-v1/fx-four-review/review.py`（Python + Pillow、Node、PowerShell 7.1+）。脚本在本包输出，调用既有 pixelfx 检查（4 通过、0 警告），用 `trace.ps1` / `Trace.cs` 内存编译工程原 `SkillTimeline`，载入 M4 `data-bridge/candidate/Assets/Data/CombatConfig.json`。12 段、7 事件与图集一致，16 种命中组合均核对 tick、段内时间、伤害、尺寸、偏移、停顿、收招；`mask` 从最低位起对应首击。全中 tick 与 `skill-runtime/RuntimeTests.cs` 预期相符（1000f/120f 第 12 tick 尚未到 100 ms）。

8 个 APNG 已逐区间比对解码 RGBA 和时长；刃风相同空白帧合并为 31 个编码帧，保留 36 帧原时序。索引 39 个路径均可读。浏览器可能钳制 2 ms 短帧，精确节拍看数据。本轮提供的是碰撞结果驱动的真实技能时钟，未重跑整房碰撞、招架取得资格、受击中断或转身；未与角色实帧、Unity 或真人操作联验。

仅在本目录归档；token 用量或压缩阈值不可读取，无法精确判断 90%。
