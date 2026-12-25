# H3 复测 · 2026-12-25

独立审阅项目原创 v03 模型与 `188bedc` 横斩，任务为核实左起双握、小跨步、平刃、249 ms 命中事件与 520 ms 右腰 +100°。只读已保存的动画，未调用动作生成器。无需付费，无外部素材；本机 Blender 5.3.1 后台重测、重渲染约半分钟，Python 3.13 + Pillow 13.0 组图约 6 秒。结论与返修点见 `progress.md`。

- `paired.png` 主视/全顶视，`trajectory.png` 轨迹/停剑角，`occlusion.png` 掌指遮挡，`onion.png` 邻姿叠图。`review.apng` 原速、`slow.apng` 四倍慢放；固定主视与去头顶视同步，末姿额外展示 800 ms，切回开头仅为重播，非动作循环。
- `timing.csv` 32 姿时序，1 帧=1 ms，hold 总计 520 ms，末帧为零时长终点；`root_offset` 指骨盆相对首帧 XYZ，非游戏位移。X 前、Y 自身右、Z 上。`trajectory.csv` 含 521 个实测时刻，`occlusion.csv` 含 32 姿两视图双手。可见率为全场首个射线命中该手的面积除以该手单独投影面积；含掌指、不含腕，逻辑像素 4×4 子采样。主视和全顶视按原镜头算遮挡，去头仅作解释。BVH 检查武器与人体表面穿插，不代表全身自碰撞检查。
- `readback/{main,top,clear}` 为未加图示的独立透明渲染，逻辑 256×192，主视 ×3，顶视 ×2；`readback/samples.json` 实测值，`readback/fingerprints.json` 本批签名；`audit.json` 含源指纹和阈值统计。和动作组 90 张同时间图比对，单图最多 8 个 RGBA 像素不同，关节位置最大差 0.000028；非逐字节相同。211/257 ms 为本组补测的近轴点。`delivery.json` 为脚本、表格与图像 SHA-256。

本目录下 PowerShell 复测，第一条只在需要从同一冻结文件重测时执行，第二条可单独从本批数据复合审阅稿。均只写本目录。版本变化会中止，切勿跨版混用。

```powershell
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --disable-autoexec '../horizontal-draw-v2/action/horizontal-draw.blend' --python-exit-code 1 --python measure.py -- 188bedcc53aee32d6b859d9cfc090788baca9a25b95fa891b56c8fb4e906987e
python -B review.py
```
