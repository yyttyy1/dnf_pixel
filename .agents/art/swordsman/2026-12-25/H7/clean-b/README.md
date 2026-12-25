# H7 普攻清稿 B1

原创白发侧身剑士 36 帧无特效普攻。256×192 原尺寸、32 PPU、脚底原点 `(128, 192)`、人物正面朝屏幕右。逐帧跟随获准的 H3 v05 投影和时间样本；249 ms 是命中点，命中版在该帧额外停 70 ms。315 ms 与 B1 头部样板像素相同，其他帧只平移母版头部和表情。

## 预览

- [关键帧索引](review/key-poses.png)
- [原速空挥，520 ms](review/empty.apng)
- [原速命中，590 ms](review/hit.apng)
- [四倍慢放命中](review/hit-slow.apng)
- [四倍慢放、反向读帧](review/empty-slow-left.apng)
- [五件源层](review/slots.png)
- [帧条全览](review/pose-strip.png)

反向读帧只辅助检查轮廓和换向，不是产品镜像接招演示。APNG 按选定时间表逐帧停留；520 ms 为结束点，无额外显示时间。

## 文件

`pixel/000/` 至 `pixel/520/` 按 `timing.csv` 的 36 行交付，`520` 是零持时的退出姿势。每格含五张真 RGBA 分件、`masks/` 中同名可见蒙版、`Full.png` 合成像素稿以及 `Body.png`（不含武器，供 H8 复用）。五件分别是头、表情、上身、下身和武器；蒙版标明该帧最终遮挡归属。没有将预览底色或刀光烤进成品。

`poses/anchors.json` 保留所有 v05 关节投影、主辅手、护手、剑尖、剑尾、双膝和脚底锚点，也包含脸、耳扣、颈根、腰部和剑的像素落点。H8 从 H7 的 300 ms 接出。具体每帧画布偏移、腿交叉、握持件图层次序见 `source/`。

## 可编辑源

从工程根目录运行：

```powershell
python -B .agents/art/swordsman/2026-12-25/H7/clean-b/source/body.py
python -B .agents/art/swordsman/2026-12-25/H7/clean-b/source/review.py
python -B .agents/art/swordsman/2026-12-25/H7/clean-b/source/check.py
```

`poses.py` 只读 v05 投影与 B1 参考锚点，写出时间和角色锚点。`body.py`、`cloth.py`、`arms.py` 以 1× 网格上的像素蒙版、部件构图和折线程序直接绘制；`review.py` 负责检查预览，`check.py` 独立复读导出 PNG 和 APNG。PNG 源不缩放、不依赖运行时工程或其他美术包。

验证记录及已核文件指纹见 `checks.json` 和同目录 `progress.md`。数据来源是本目录之外的只读 `H7/v02/B`、`H7/v02/B1`、`horizontal-draw-v2/action/v05`，本包没有改写这些上游目录。
