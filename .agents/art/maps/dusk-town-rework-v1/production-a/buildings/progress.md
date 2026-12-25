# 铃庭环街 A · 道场与公告栏

2026-12-25 12:43（上海）。左街分件交付，已通知组装。两个建筑共 12 张原生 RGBA，`placement.json` 逐项给出相对路径、图层、左上角（640×360，含首像素）。按清单中同层先后顺序叠加。公共灯位 (82,133)、(177,138)、(200,175) 由街具组交付。本包没有公共灯、动态状态或交互文案。

| Tiled 层 | 道场 | 公告栏 |
| --- | --- | --- |
| 06_ground_shadow | dojo-shadow | board-shadow |
| 07_buildings_back | dojo-wings | board-parterre |
| 08_buildings_main | dojo-hall | board-timber |
| 09_buildings_front | dojo-steps、dojo-ridge、dojo-crest、dojo-banners | board-roof、board-notices |

`python -B paint.py` 重绘全部分件及 [原生图](proof.png)、[四倍透明图](proof-4x.png)。二次修正右檐底漏色、门铜扣、公告栏投影与石脚。`python -B verify.py` 回读清单与同项目 PNG，检查像素一致性、图层、透明度、障碍、HUD、可达脚点和角色比例，写出 [审查数据](audit.json)、[街景原图](street.png)、[街景 4×](street-4x.png) 和 [脚点与角色 3×](scale-and-walk-3x.png)。除阴影外，分件 Alpha 都只有 0/255。

| 对象 | 硬像素包围盒（含边） | 交互点 | 至最近硬像素 | 断桥 / 通桥压脚 |
| --- | --- | --- | --- | --- |
| 道场 | x53–188，y40–137 | (118,149) | 12 px | 0 / 0 |
| 公告栏及花池 | x192–270，y122–175 | (232,186) | 16.28 px | 0 / 0 |

使用 `../../concept-review/review.py` 按 TMX 和现有配置复算。断桥可达 71,862 点，通桥 74,894 点。两交互中心均可站，命中自身，无硬像素盖住 HUD。对照图左上为空景，右上青色为可达脚点（此局部两态相同），白十字为中心，黄十字为右 32、下 15 px。下排按待机原图底部锚点、0.44 倍最近邻模拟两种站位。角色在前，中心站位挡公告纸矩形 216/490 px，未挡剑徽；侧站 (150,164)、(264,201) 均在触发范围内，剑徽与纸面遮挡 0。估算以角色贴图 Alpha 与矩形求交，不代替 Unity 实机。

来源、绘制方法与许可见 [README.md](README.md)。组装与运行验收由主会话负责，未改项目其他路径，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；阶段信息仅在独占目录保存并交主会话。
