# 暮铃镇 · Tiled 脚手架检查

由 `check_scaffold.py --record` 生成。**结构、几何与导出复现通过；概念未选、正式美术未通过。**

## 布局与锚点

![脚底、HUD、障碍与建筑格覆盖](layout-guide.png)

游戏坐标出生点 `(320, 110)`，Tiled 为 `(320, 250)`。脚底含边界 X=28–612、Y=34–326。取 CSV 点与 `RefreshTownObstacles` 中 11 个固定、1 个条件矩形，在各边外扩 7 px 后，仅内部禁行。

以 1 px 四邻连通计算，断桥 **71,862**、修桥 **74,894** 个可达站位。按严格距离 <40 px、同距保留 CSV 首项计算，救人前均能触发九点。救人后游戏会跳过裂墙。

| ID | 游戏中心 | Tiled 中心 | 断桥最近站位（游戏） | 修桥最近站位（游戏） |
|---|---|---|---|---|
| `dojo` | (118, 211) | (118, 149) | (118, 211) | (118, 211) |
| `notice_board` | (232, 174) | (232, 186) | (232, 174) | (232, 174) |
| `workshop` | (334, 211) | (334, 149) | (334, 211) | (334, 211) |
| `storage` | (432, 180) | (432, 180) | (432, 180) | (432, 180) |
| `inn` | (520, 122) | (520, 238) | (520, 122) | (520, 122) |
| `gate` | (318, 74) | (318, 286) | (318, 74) | (318, 74) |
| `bridge` | (108, 112) | (108, 248) | (124, 112) | (108, 112) |
| `clock` | (580, 196) | (580, 164) | (586, 196) | (586, 196) |
| `cracked_wall` | (562, 86) | (562, 274) | (562, 86) | (562, 86) |

断桥从东岸触发；修桥后桥心可站。钟楼中心在旅馆扩展区内，保留东侧通道。山门双柱之间 X=286–350 可站。

红色：07–09 非空建筑格与可达脚底采样交集，断桥 **6,472** 点、修桥 **6,472** 点。按 `(x//8, (360−y)//8)` 取格；这提示仓库下方等位置需对齐，不等于运行时新增碰撞。

对象层仅作核对，默认隐藏：`90_objects_anchors` × 10、`obstacles_raw` × 12、`obstacles_expanded7` × 12、`hud_safe` × 3、`walkable` × 1。

HUD 安全区（左上原点，右下不含）：`hud_top` (0, 0, 640, 34)、`hud_bottom` (0, 337, 640, 360)、`interaction_prompt_safe` (193, 308, 447, 331)。

## Tiled 1.12.2 解析

固定正交 80×45、8 px；22 层 CSV 与 Tiled 导出 JSON 的每个 GID 一致。四张 64×64 RGBA 均为占位。

| TMX → TSX | TSX → PNG | GID | Alpha |
|---|---|---|---|
| `tilesets/terrain.tsx` | `../tiles/terrain.png` | 1–64 | 45–255 |
| `tilesets/buildings.tsx` | `../tiles/landmarks.png` | 65–128 | 45–255 |
| `tilesets/props.tsx` | `../tiles/props.png` | 129–192 | 45–255 |
| `tilesets/states.tsx` | `../tiles/states.png` | 193–256 | 0–255 |

| 层名 | 格数 | 非零格 | 使用 GID |
|---|---:|---:|---|
| `00_ground_base` | 3600 | 3600 | 1 |
| `01_ground_grass_detail` | 3600 | 212 | 2 |
| `02_paths` | 3600 | 754 | 3 |
| `03_plaza` | 3600 | 264 | 4 |
| `04_path_edging` | 3600 | 70 | 7 |
| `05_water` | 3600 | 360 | 5 |
| `06_ground_shadow` | 3600 | 140 | 8 |
| `07_buildings_back` | 3600 | 460 | 65 |
| `08_buildings_main` | 3600 | 414 | 66 |
| `09_buildings_front` | 3600 | 57 | 67 |
| `10_props_back` | 3600 | 100 | 129 |
| `11_props_main` | 3600 | 70 | 130 |
| `12_foliage` | 3600 | 336 | 131 |
| `13_lamps_and_lights` | 3600 | 6 | 133 |
| `14_foreground_canopy` | 3600 | 0 | 空槽 |
| `15_state_bridge_open` | 3600 | 0 | 空槽 |
| `16_state_clock_stopped` | 3600 | 0 | 空槽 |
| `17_state_clock_ringing` | 3600 | 0 | 空槽 |
| `18_state_inn_open` | 3600 | 0 | 空槽 |
| `19_state_lamps_gate_on` | 3600 | 0 | 空槽 |
| `20_state_lamps_all_on` | 3600 | 0 | 空槽 |
| `21_state_lamplighter_rescued` | 3600 | 0 | 空槽 |

## 诊断导出

原件与仅含地图、四个 TSX 和四个 PNG 的副本各导八图，640×360 RGBA 逐字节相同。另在临时副本同时置入七个不同测试格，七层各自只导出自身的 8×8，底图无变化。

| 文件 | Alpha | 非零 Alpha 像素 | 包围盒 | RGBA SHA-256 前 16 位 |
|---|---|---:|---|---|
| `town_base.png` | 255–255 | 230400 | (0, 0, 640, 360) | `b5108e2386092a27` |
| `town_bridge_open.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_clock_stopped.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_clock_ringing.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_inn_open.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_lamp_gate_on.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_lamps_all_on.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |
| `town_lamplighter_rescued.png` | 0–0 | 0 | 空 | `0b150fd32588b1da` |

14–21 为空。七张全透明状态图仅证明空槽导出结果，正式验收必须拒收。未进行 Unity 导入、手感或图像质量验收。
