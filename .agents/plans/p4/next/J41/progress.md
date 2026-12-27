# J41 · 候钟埠 · 2026-12-26 上海

**地图包已交付，可供 J42 取用。** [原寸静景](evidence/still.png) · [双席叠图](evidence/arrival.png) · [各门近身与离门对照](evidence/thresholds.png) · [通路图](evidence/routes.png)。候钟埠仅作特殊副本入口，暮铃镇仍是唯一主城。当前为静态资源和离线验收，未合回工程、未运行 Unity、Player、真人试玩或联机。

## 接入

唯一开发基准 `.agents/tmp/p4-j16/Project/`，`built-input.sha256` 清单摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。独占包 [21 项指纹](outputs.sha256) 以 J41 目录为相对根，清单摘要 `a856e0077fd7c49e0d655873a0f421244d4a61c6d58fc5ff613ecb32976f6f7b`。

1. 由 J42 在隔离候选运行其 `apply.py`，读取 `J41/render/bell_quay_` 下缀 `base.png`、`state.png`、`state_b.png`、`foreground.png`、`objects.json`、`walkmask.bytes` 六项，原字节存为 `Assets/Resources/TownV02/Quay/` 下同名 `.bytes`。`walkmask.png` 只作目检。以本次最终 `base` / `foreground`（摘要开头 `9c0a9eac` / `4279db54`）覆盖早期试接副本中的对应资源；已通知 J42。
2. 640×360、原点左上、整数像素、Point、Clamp、无压缩与 mip，显示 ×2。底景 → 互斥钟摆 A 或 B（每 480 ms 交替，静止取 A）→ P01 环光 → P02 图符 → 人物 → 前景。铜座、门形和固定门牌独立可读；近身提示和传送确认由 J42 负责。P01、P02、人物仅用于 evidence，未烘入地图。
3. [对象表](render/bell_quay_objects.json) 中 `center` 是脚点交互中心，严格距离 `<32`，`marker` 是 24×24 图符中心。五门的 `solo` / `duo` 指退到本门外；`home_ring` 的同名值是从主城抵埠的落点，与 `arrival` 一致。实际回镇用 `returnToTown.solo=(782,602)`。四章回响只设单席，北院和南阵保留双席。回退时用集成前隔离副本，连同 J42 的资源读取与切图入口整体撤回；地图包本身无存档写入。

## 制作与复核

[Tiled 地图](tiled/BellQuay.tmx)、[外置图块集](tiled/BellQuay.tsx) 和 [图集](tiled/BellQuay.png) 同目录编辑。16 个美术层、1 个隐藏对象层，8×8 去重图块 6,045 枚。使用 [原生像素源稿](source/quay.py) 制作云海、木栈、绳栏、绳铃、吊斗、潮尺、月镜和双钟；屋瓦、梁柱、灯与花木取自 [项目自有素材](source/materials.json)，中文牌为本机宋体 12 px 二值栅格。双席叠图用 J16 剑士与自有女召唤师站姿，详见 [叠图来源](evidence/inputs.sha256)。

在工程根目录，Python 3.13、Pillow 13、Tiled 1.12.2：

```powershell
python -B .agents/plans/p4/next/J41/source/build.py --export
python -B .agents/plans/p4/next/J41/source/check.py
```

`--export` 保留 Tiled 修改，按层名编号分组导出，隐藏对象层 `floor` 多边形扣除半径 7 的方形脚底一次；修改锚点需同步对象表。省略 `--export` 会从原始像素源稿重建、覆盖 Tiled 文件，并逐像素比对源图与四个导出层。

- 已用 `tmxrasterizer` 导出并独立回读，四层一致，状态与前景 Alpha 为 0 或 255。复核 P01 阵心、帧格、双席和回镇落点，P02 六门目的地、交互中心及待机/近身标；前景与 12 个标识的有效像素、六块牌文字框、可走脚点均无重叠。
- [寻路数据](evidence/routes.json)：`walkmask.bytes` 顶行优先、每行 640 字节，255 可走、0 禁入。66,504 个可走点全部连通，孤岛 0；单席及两席各到六中心 18 条、六中心反向到南阵 6 条（南阵自身 0 步）、10 个离门/抵埠落点到南阵均通过。落点均不在触发半径内，65×29 阵面全白。圈内 16,847 个开放整数脚点逐点检查，到本门连线不穿墙。
- 对脚点图再按 49×49 方框内缩做宽度检查，从中轴可到四侧中心、北院 `(320,109)` 及南阵 `(320,276)` 两处圈内站位，满足栈道中线至少 48 px。路线图绿色为可走脚点，黄线为宽路到圈内，红心为交互中心，蓝方块为离门和抵埠点。此检查不改变运行掩码。

本会话无法取得准确的上下文用量与压缩阈值；阶段记录留在本独占包。
