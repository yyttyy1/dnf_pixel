# A 铃庭环街 · 工坊分层像素源

2026-12-25。主会话确认选 A，独占 `production-a/workshop/`。阶段：按批准的 A 构图重绘工坊，已交汇合会话。上轮暖色局部研究另见 `../../workshop-study/progress.md`。

- `../../concepts-v2/concept-a.png`：参考蓝灰瓦、铁箍高烟囱、左门右炉、红灯笼、门前铁砧的尺寸和相对位置；不从图中提取正式素材。`../../tiled-scaffold/tiled/DuskTown.tmx` 校准工坊交互点 `(334,149)`，障碍 `(272,38,125,98)`。与汇合会话约定：上沿避开 y≤33，右下避开仓库，通道不铺硬轮廓。世界 `(x,y)` 为左上原生像素。
- 原创手写点阵 `paint.py` 在原生网格上以 1 px 画笔逐层绘制。蓝灰筒瓦、窗灯、砖色层次和铜质门扣取自本项目 A 配色方向；烟囱是铁箍砖窑，右侧置明火、贴墙木桶、砧上斜锤，左边配小红灯笼和门灯。保留 A 原构图无烟状态。没有引入外部素材、截图或第三方图层，绘制代码不读输入图片。出图只用本机 Python 和 Pillow。

## 交付

`placement.json` 是供组图的顶层数组；每条 `file` 为同目录相对路径，`layer` 对应 TMX 层名，`x,y` 是左上角。原生 1× RGBA，无抗锯齿，仅环境阴影与炉火反照使用分级半透明。前景按清单顺序依次叠加。

| 层 | 素材 | 左上角 |
| --- | --- | --- |
| 06_ground_shadow | workshop-shadow.png | 280,98 |
| 07_buildings_back | workshop-blue-eaves.png | 273,55 |
| 08_buildings_main | workshop-hall.png | 285,42 |
| 09_buildings_front | workshop-kiln.png | 335,100 |
| 09_buildings_front | workshop-threshold.png | 294,97 |
| 09_buildings_front | workshop-lanterns.png | 276,93 |

## 验证和限制

1. `python paint.py` 重绘 6 个透明 PNG 和定位表，`proof-4x.png` 为独立透明合成检查图。`python verify.py` 回读清单，验证原色和透明通道、层名、左上坐标、TMX 交互点及障碍外扩边界，并写出 `sha256.json`。程序对照原始合成和按交付清单复建结果，两者像素完全一致。
2. 可见硬轮廓 x273–371、y42–138；阴影最下 y139。均在扩展障碍开区间 `(265,404) × (31,143)` 内。最东一列与仓库 x372 起分离，无压脚像素。`(334,149)` 透明，最近硬像素距其约 11.4 px。
3. `town-preview.png` 为 640×360 A 案镇中对位，`town-detail-4x.png` 为门前街角放大。两者只用于检查：在内存重放本项目 `../../concepts-v2/preview.py` 的 A 背景、关闭旧工坊与侧檐，再叠加交付图层，未裁用概念图作素材。正式地表就绪时，重跑 `verify.py` 还会输出 `terrain-placement.png`。主会话负责最终 Tiled 组合和接入；这里未验收 Unity，未改场景、正式运行资源、Git 或配置。
4. token 用量或压缩阈值不可读取，无法精确判断 90%；阶段信息已交主会话。
