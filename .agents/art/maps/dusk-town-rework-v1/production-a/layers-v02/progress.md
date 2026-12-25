# 铃庭环街 v02 · 多屏分层候选

2026-12-25 上海。已交 [Tiled 源图](tiled/DuskTown.tmx)、[运行图](exports/)、[原尺寸对照](proof-1x.png)、[四倍对照](proof-4x.png)、[深浅底检查](alpha-4x.png)、[来源与检验清单](provenance.json)。两两对照左为初始、右为相应变化：桥与裂墙、钟与旅馆、门灯、街灯。已核看三张对照。仅在本包内生成；无 NPC。通行和试玩组已收到桥位、站点与图层顺序。

`variants/` 有八张静态合成图：[初始](variants/initial.png)、[修桥](variants/bridge.png)、[修钟](variants/clock.png)、[镇口双灯](variants/gate.png)、[全街与归灯](variants/rescued.png)、[营业](variants/inn.png)、[桥路全灯营业](variants/bridge-all-inn.png)、[钟路全灯营业](variants/clock-all-inn.png)。初始 PNG 的 SHA-256 与 `../districts-v02/world.png` 同为 `87c6f6bdc1cfb89871cd8b73b74e921f880f3588d04b06414b85cf5380ea2123`。这些是视觉组合检查，不表示游戏内所有组合已开放。

## 复跑

在本目录用 Python 3.13、Pillow 13.0.0、Tiled 1.12.2（默认 `C:/Program Files/Tiled`，可传 `--tiled-dir`）运行。已实跑两条命令通过。

```powershell
python -B build.py
python -B build.py --check
```

第一条由同级原创素材与 `../../tiled-scaffold/check_scaffold.py` 中的图层契约重建。先在本包临时目录校验，若检测到手改产物先报错，须另存手工版。第二条从头复建并对照现有 28 份生成物及清单，无交付写入。只查看与编辑时可单独搬走 `tiled/` 九个文件，保持内部相对路径。手工导出 `town_base` 需隐藏 16；单层各自导出 15–21，原始 1× 整幅、不平滑、不裁透明边。

[planes.py](planes.py) 重放 `districts-v02/build.py` 的地表、树、花径、街具和主建筑绘制阶段，只用获准 PNG 进行校验；按静态画面实际遮挡裁去被挡片段，静态阴影在原接收面取合成色，以避免 Qt 与 Pillow 透明取整偏差。移动遮挡物或变更地面后应在原始分片重新生成相应遮挡和阴影。[tilemap.py](tilemap.py) 复用 `../assembly/assemble.py` 的 8×8 图集去重和 CSV 工具，生成 192×108 正交地图、4 套外部 TSX/PNG 和 22 个非空可编辑层，默认显示 00–14 与 16。另有 3 个隐藏点层：结构参考、9 个游览脚点、35 个灯心。结构参考的 `bridge` 为河湾左上 (120,410)，不作交互中心；碰撞和交互站位以导航组为准。[设计约定](DECISIONS.md)。

## 层序与验证

1536×864 RGBA，世界左上原点、原生尺寸；镜头 640×360。以下按运行顺序列出。两钟的吊点 (1303,206)、表盘中心 (1303,241) 共用。19 的双门灯分翼移动，20 从原 `states` 六套光晕与灯芯按 33 个熄灯灯杆的局部 (7,12) 对位复用。

| 层 | exports/ 文件 | 非透明像素 | 用法 |
|---|---|---:|---|
| 00–14 | town_base.png | 1,327,104 | 全不透明，断桥、空钟室、熄灯 |
| 15 | town_bridge_open.png | 1,002 | 仅修桥；补板 x175–212、y455–481，覆盖全部断茬 |
| 16 | town_clock_stopped.png | 169 | 默认或修桥 |
| 17 | town_clock_ringing.png | 188 | 修钟时替换 16，关闭 15 |
| 19 | town_lamp_gate_on.png | 880 | 通关或全街；(657,754)、(783,754) |
| 20 | town_lamps_all_on.png | 10,466 | 全街额外显示；需同时开 19 |
| 18 | town_inn_open.png | 1,270 | 营业门窗、店徽与台阶 |
| 21 | town_lamplighter_rescued.png | 396 | 隐藏救援后裂墙提灯、绳结，仅环境 |

独立目录内由 Tiled 导 JSON 核 GID、层序、对象坐标及可见性，再用 `tmxrasterizer.exe` 导出默认图与八张分图。22 层按 GID 回拼 RGBA 零差异，独立复导 Alpha 及预乘通道误差均为 0。初始叠图对获批图差 0 像素。七状态 21 对交集仅 16/17；[review.py](review.py) 按三路线 × 三种灯态 × 是否营业核对 18 种变化掩模均通过，修桥、修钟、普通亮灯、全街救援单独相对初始各变 972、230、876、11,717 像素。未执行 Unity 接入、存档、游戏逻辑或碰撞验收；未提交。

token 用量或压缩阈值不可读取，无法精确判断 90%；此记录仅在独占目录，主会话统一交接。
