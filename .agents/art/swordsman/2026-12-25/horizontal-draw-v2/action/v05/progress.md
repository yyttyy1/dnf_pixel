# 横扫 v05 · 三处穿插已校正，供动作观感复核

2026-12-25。只写本目录，保留 v04 源和 v03 母版。成品候选为可编辑三维动作底稿 `horizontal-draw.blend`，SHA-256 `4a1d9c55a5eb07f69e10d06689e9657bbe338e6db7a2c9b2c7fc40fddb4a122a`。未清稿、未画特效、未改 Unity，待确认动作。原输入为 `../v04/`、`../../model/v03/build.py`、同日 `draw-review-v3/v04/` 独立复核与 `reference-92/observations.md` 的起手、斩击观察，未使用视频像素。

先看 [新旧同镜头对照](compare.png)、[原速](attack.gif)、[四倍慢放](slow.gif)、[362 ms 主视与俯视](perspective.png)。`attack.apng` 含 249 ms 精确事件和 362 ms 样本，`timing.csv` 为选帧表。普通 GIF 10 ms 量化，命中显示在 250 ms，缩投区用 350 与 368 ms，不把 362 ms 帧强行停留。各回放在动作结束后额外停 800 ms 再开始，不是回待机。另有 `compare-249.png`、`sheet.png`、`sheet-top.png`、`sheet-top-clear.png`、`direction.png`、`top*.gif` 和 `frames/` 的透明 Blender 渲染。

## 改了什么

在原骨架上给双锁骨加俯角、左肘外让、右肘绕柄让位。起手将同一柄向自身左边再移 2.2、下移 1.5；送柄时顺着腰侧通过，220 ms 柄心比 v04 低 7.9，至 249 ms 回到原命中点。这个短暂的高度变化是本版主要观感复核项。刃面、朝向、腕在柄上的抓握角、头部、步幅与骨盆轨迹仍按 v04。手先向前、剑尖仍拖在身后，肩胯继续转。249 ms 只调右肩肘，柄心、护手与剑尖三维坐标不变，右手掌心差小于 0.000071。

315 ms 的 28 个世界坐标逐项等于 H3 v04，固定主视、顶视、去头顶视三张**同样从 .blend 重开渲染**的 RGBA 差异各 0 像素，H7 可沿用原底。315–520 ms 测点最大浮点差 0.0000085。直接摆姿的旧渲染和重开文件的渲染属于两种取样流程，跨流程比 315 ms 可有主视 3、顶视 2 个边缘像素差。`compare.png` 使用同流程对照。

## 复验

`measure.py` 源自 `draw-review-v3/v04/measure.py`，不导入动作脚本，后台重新打开成品，校验校准文件中的 42 骨、140 网格和三机位，再按 0–520 每整毫秒测 521 姿。汇总在 [checks.json](checks.json)，逐时刻见 [trajectory.csv](trajectory.csv) 和 `readback/samples.json`。这是动作组本地复测，不冒充另一轮 H3 人工复核。

- 非相邻肢体、手臂对头脸、手及前臂对躯干等网格交叉从 v04 的 293 个样本降至 0；剑和身体非握持误碰 0，双掌脱柄 0。v04 原峰值分别为左肘与腰带 2.879、右护腕与左手指 1.183、右上臂与下颌 3.172；深度是内顶点到对侧壳体的最大采样距离，不是最小推离量。
- 同侧连续关节、衣物接缝不按跨肢穿插计。另以 `attachments.py` 测肩至肘 18 的中心线和衣物最远交点：左臂与背心从 15.75 回到 9.27，右臂由 4.15 到 7.52；左右与衬衣最远分别 4.42、6.06。仍有肩部嵌入刚性衣壳的附着，未见肘部进入上衣、臂中心线切入颈和领。`upper_attachments` 另列外壳交线最远点，二者不可混用。不是全模型零重叠。
- 起手两掌相对胸朝向侧距为右 −13.42、左 −7.20；剑 −166° 指后。249 ms −17° 命中，490–520 ms 右腰 +100° 保持。骨盆 34–36、前脚小迈 5、后脚掌固定。剑长 79.99998–80.00005，刃面最大倾角 4.859°，护手与剑宽方向差小于 0.00008°，最大掌柄投影误差 0.02215 px。220 ms 两掌主视可见 84.0% / 83.4%，249 ms 为 87.0% / 49.2%。
- 357–368 ms 护手至剑尖主视投影短于 6 px，只有 362 ms 一个整毫秒小于 1 px（0.041 px）。该刻两掌可见 4.3% / 3.3%，属真实沿镜头遮挡。未加长剑或更改镜头。所有视图无裁切，回放时长校验通过。

在本目录执行 `python -X utf8 -B verify.py` 可核对现有交付。若要重建，先在同级副本保留当前文件及下列脚本的基线输入；按脚本的 v05 路径约定执行，重建会改变 .blend 指纹。Blender 5.3.1，后台 2 线程。

```powershell
$sweepBlender='D:/Blender Foundation/Blender 5.3/blender.exe'
& $sweepBlender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 --python animate.py -- --audit
$sweepDigest=(Get-FileHash -LiteralPath horizontal-draw.blend -Algorithm SHA256).Hash.ToLowerInvariant()
& $sweepBlender -b -t 2 --factory-startup --disable-autoexec horizontal-draw.blend --python-exit-code 1 --python measure.py -- $sweepDigest
& $sweepBlender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 --python attachments.py
python -X utf8 -B preview.py
python -X utf8 -B verify.py
```

上下文 token 用量或压缩阈值不可读取，无法精确判断 90%。本分工仅写 `action/v05/`；项目交接由主会话统一保存。
