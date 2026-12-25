# H4 · 近正侧行走 A，2026-12-25

仅 `swordsman_walk_0`（0 ms，右脚跟落地）单姿试摆，沿用 `walk-v3` 机位、落脚点和握剑投影。待机仍为 `IdleV2/hero_idle_0.png` 原图。此包供选稿，未扩帧、未改上游、未接入游戏。

## 保存的 A 稿

- `profile.png`：修色后的 A 版，256 × 192 RGBA，SHA-256 `8116c64612c2fbf8f1ab84476b9c8de452b2189973e5d41493a77b3c02ac9d65`。
- `profile-before-elbow.png`：重跑前的 A 原稿，SHA-256 `8607697c3f688adc5ac4ac350196095ba44a09726c7e48043b36690bf7b573ba`。
- `strip.png` 对照斜侧待机、单姿及原待机；`comparison.png` 对照旧底稿、A 和前后肢体分色；`inspect.png` 为局部 7× 最近邻放大，`regions.png` 为遮挡检查图。

## 头部来源与复跑

先核对原 `measurements.json` 中 6 项 SHA-256，全部一致。以 `.agents/art/swordsman/2026-12-25/` 为基准，以下两图原样复制并读回逐字节校验。复跑后 `measurements.json` 追踪本包快照，后续 H7 改稿不会改动本次 A 的头部。

| H7 原件 | 本包快照 | SHA-256 |
| --- | --- | --- |
| `H7/v02/pixel/Head.png` | `head-A/Head.png` | `5a8a99fae676ca0487d5d4563c857843759b2f352564b761c4d847bf8626f453` |
| `H7/v02/pixel/Expression.png` | `head-A/Expression.png` | `d42b6be85fd391560eba5dd2689b55b3786069ae6660ff48a7c6941e2644255f` |

在本目录执行 `python -B compare.py`（Windows，Pillow 13.0.0，微软雅黑），再读回 `measurements.json` 与 PNG。16 个锚点相对原投影最大误差 0.6291 px（护手），头框左上 (103, 74)、57 × 55，足底边界右 180 / 左 179；两握点同时落在手与剑柄上，剑从 x=137 至 210 逐列连续。待机回读 RGBA 与原图逐字节相同。

## 远肘复核

两版逐像素比对：48 个 RGBA 像素变化，全部位于 x=144–151、y=138–148（含端点）。其中 44 个只改颜色，4 个沿远肘外沿由透明变为实色： (150, 138)、(151, 139–141)。无像素由实变透明；成图 Alpha 仅 0/255。两个握点颜色均保留。已检查 1×、3× 与局部放大，远肘外沿及两拳之间的蓝色柄缠可辨。远肘投影 (147, 142) 有远臂底色，但最上层是腕甲描边；分色图圆圈标的是投影位置，不代表该像素露出远臂。此单姿不验证整段行走的滑步与转向衔接。
