# A 铃庭环街 · 西湾系铃木桥

2026-12-25 · `production-a/bridge/` v1 · 供 Tiled 组装的正式分层候选。项目原创，分片已交组装，未接入 Unity。用户已选 A 构图，桥的局部画面仍待整镇审阅。

## 复做与交付

在本目录运行 `python -B paint.py` 和 `python -B verify.py`。前者只读手写点阵，把桥板纹理、破口、立桩、扣件、阴影和修后单层写成原生 RGBA。后者从清单解码、逐字节比对图层位置，读取当前地表与项目几何校验器复验，生成检查图、[测量记录](measurements.json)和[交付摘要](sha256.json)。本机 Python / Pillow；无新增依赖或付费。耗时约 8 分钟，含两次地表对位。无需开窗口。

输入与约束：[A 选稿](../../concepts-v2/concept-a.png)、[实测脚底](../../concept-review/progress.md)、[地表](../terrain/preview.png)、[组装接口](../assembly/README.md)。提示：暮色西湾，保留嵌桩断桥，铜丝绳接通六块浅色补板，西台捆扎旧绳和红布，东台为可踩的平扣。原生单像素簇，不从概念图、参考游戏或第三方图像截取纹理。设计参数见 [DECISIONS.md](DECISIONS.md)。

[placement.json](placement.json) 为唯一分片入口。原点为左上，PNG 均为真实 Alpha，叠片顺序为表中顺序。第 15 层仅在 `town.bridge=repaired` 时显示，修钟不叠加。

| 图层 | 文件 | x,y | 用途 |
| --- | --- | --- | --- |
| 06_ground_shadow | bridge-shadow.png | 28,238 | 岸地接触影和湿木下沿 |
| 07_buildings_back | bridge-bollards.png | 26,227 | 西侧双桩、后索、远沿 |
| 08_buildings_main | bridge-decks.png | 26,239 | 两岸栈板、铁钉 |
| 08_buildings_main | bridge-break.png | 55,237 | 破口、旧绳端和木茬，修后全覆盖 |
| 09_buildings_front | bridge-fittings.png | 26,235 | 西侧近桩、东侧平嵌铜扣 |
| 15_state_bridge_open | town_bridge_open.png | 0,0 | 640×360 全画幅，6 块补板及铜绳，非零 Alpha 范围 x55–92 y237–263 |

`preview-broken.png` / `preview-repaired.png` 是只叠地表的 1× 全图。`proof-1x.png`、`proof-4x.png`、`proof-8x.png` 上断下通；`alpha-4x.png` 左断桥、中独立修复、右合成。预览不作为组装素材。检查结果见 [progress.md](progress.md)。
