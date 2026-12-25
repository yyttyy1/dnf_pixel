Handed over at min 10 of 10 (104 %), OVER BUDGET. Open: none.

# 2026-12-25 · 霜蓝阔袖与嵌金宽脊剑 · 待机、走跑及过渡

[四套对照](overview.png) · [4× 握柄遮挡](grip.png) · [慢走](walk.apng) · [跑步](run.apng) · [待机](idle.apng) · [帧索引与时钟](manifest.json) · [检查读回](checks.json)

复用已通过的 `motion-v06` 慢走 24 姿、跑步 14 姿、`Assets/Art/Characters/Swordsman/IdleV2` 斜站 6 姿及同日 [motion-link-v01](../motion-link-v01/) 起步、停步、提速、减速 252 姿，共 296 姿。输入是本项目原创已存稿，阔袖和宽剑调用 [H11/source/fit.py](../H11/source/fit.py) 的肩肘、刃面和色阶方案，未复测原 H11 旧动作。原版与换件同用右手单握和同一时钟，无副握。已与动作组、城镇 `stroll-v02` 组同步冻结版图集与读取方式。

## 接口

`manifest.js` 用普通 script 加载，暴露 `window.OUTFIT_MOTION`。`slots[id]` 查 `SwordMotion` 的当前动作帧，`pages[slot >> 6][look]` 返回本目录下 PNG 的相对路径；`look` 是 `base` 原装、`sleeve` 仅换袖、`sword` 仅换剑、`both` 同换。每页 8 列、至多 8 行，格数不足的末行透明。换装只改 `look`，不重启动作。优先读成品图集；部件另给制作端使用。

```js
const index = window.OUTFIT_MOTION;
const slot = index.slots[frame.id];
const png = index.pages[slot >> 6][look]; // 相对本文件夹的路径，预先加载到 images[png]
const sx = (slot & 7) * 256, sy = ((slot & 63) >> 3) * 192;
ctx.drawImage(images[png], sx, sy, 256, 192, -128, -192, 256, 192);
```

绘制前把原点放到画布底中 pivot (128,192)，关闭平滑；脚底基准 (128,179.5)，脚跟/脚掌 y 是下侧排他边界，近/远侧 180/179，不能以待机剑尖定位。若按脚底基准放置，把上例目标 y 改为 −179.5。32 PPU，左上为零，朝右；左向整体翻转，像素列 x′=255−x。`manifest.json.frames[id]` 给出 `hold_ms`、`dx`、`contacts`、`anchors`，主循环另有 `start_ms`，源时钟与动作组一致。

| 页 | id | 格位 | 时钟 |
|---|---|---|---|
| 0 | w00…23 | 0…23 | 24 × 50 ms = 1200 ms |
| 0 | r00…13 | 24…37 | 14 × 30 ms = 420 ms |
| 0 | i00…05 | 38…43 | 700/180/400/70/110/220 ms，共 1680 ms |
| 1…4 | s、p、a、b 各过渡 | 64…315 | 30 ms/姿，顺序和位移以动作控制器为准 |

## 分件与实测

读 [parts](parts/) 同名 RGBA 与 [masks](masks/) 同名 8 位灰度可见蒙版，页 0 无后缀，其余为 `-1` 至 `-4`。按 `combinations[look]` 取五件：Head、Expression、UpperBody、LowerBody、Weapon，仅后两种替换件 `UpperBody-wide`、`Weapon-wide` 需切换对应原件和蒙版。白色实显，黑色遮挡，五张遮挡图互斥。原件保留隐藏像素，不能直接用整件透明度互盖。袖子和剑刃外扩仅占原空白；原腕甲、手指、头脸与靴的遮挡顺序不变。走跑从原生成器合成入参拆分，避免按颜色误选同色腕甲和刀面；过渡来自 `bridges()` 分层。

待机只有 128² 扁平原图，原位加透明边 (+64,+64)，按 [H1](../H1/README.md) 和已有表情标注切出可见区域，手掌下补隐藏剑柄；待机关节为标注估计，隐藏身体未完整重绘。这套蒙版只验证指定四组组合。城镇按共同底中 pivot 用 Point 采样 0.44×；展示底图只取自 [districts-v02/world.png](../../../maps/dusk-town-rework-v1/production-a/districts-v02/world.png) 铃花圆庭局部，未烘焙进图集。

从磁盘独立读回各部件及蒙版，二值透明通过，296 张原装与冻结版 `motion-link-v01/frames` 逐像素差 0，四组 1184 次重组均与相应图集等值。530 个支撑锚点实像有效；每姿两柄均覆盖主握、护手、柄尾和剑尖，主握由上身手掌遮住，11×11 握持邻域不变。修复加宽后慢走 6 姿在手、膝附近挤闭的空隙，四组无新增封闭空隙、无原轮廓损失；所有替换均有可见差异，镜像后 0.44× 采样等值。三个 APNG 按原时长及画面逐姿复读，未额外停帧。

| 相较原装变化的像素数 | 仅换袖 1× / 0.44× | 仅换剑 1× / 0.44× | 双换 1× / 0.44× |
|---|---|---|---|
| 慢走 | 221–252 / 42–50 | 275–320 / 51–61 | 505–559 / 97–109 |
| 跑步 | 241–443 / 46–83 | 321–354 / 59–72 | 574–781 / 110–153 |
| 待机 | 274–275 / 53–54 | 211–213 / 40–43 | 485–488 / 94–96 |
| 过渡 | 147–413 / 28–80 | 87–305 / 13–60 | 261–718 / 47–140 |

0.44× 下蓝袖和刃宽较易辨认，铜金细线会随采样间断，过渡最短投影的换剑差仅 13 px。保留 IdleV2 和 B1 本身的比例、纹理差异。仅为本地资产验证，未做 Unity 接入或玩家试玩判定；未改工程、用户档、上游、动作时钟或小拔刀选稿，未提交 Git。

本目录用工作区 Python 3.13、Pillow 13、Windows 微软雅黑粗体（仅展示文字）依次运行 `python -B build.py`、`python -B check.py`、`python -B review.py`，要求同级动作组已有冻结脚本和导出。`pixelcore` 静图检查见 [shots/LOG.md](shots/LOG.md)。token 用量或压缩阈值不可读取，无法精确判断 90%；本单只写包内，公共交接由协调会话处理。
