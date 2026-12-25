# 暮铃镇 · Tiled 生产蓝图 v1

2026-12-25 · 待选稿后的制作规范。目前不创建正式 tile、地图、导出工具或 Unity 资产。运行数值、九个锚点、十一处固定障碍和一处桥口条件障碍以[接入契约](../../../../docs/暮铃镇地图接入契约-v1.md)为准；[美术计划](../../../../docs/暮铃镇地图美术重制计划书-v1.md)规定视觉标准。`concepts/` 与 `studies/` 只供构图选择，不作为整图贴片导入。

## 源文件与流程

1. 用户选定构图后，先做 `layout-guide.png`：640×360 画布叠加游戏脚底、40 px 交互半径、7 px 障碍外扩、回城点和 HUD 安全区，先验证两种桥状态可达，再定建筑门口。六设施为道场、公告栏、工坊、仓库、旅馆、山门；另标桥、钟两处修复及裂墙线索。摆位无法匹配时记录差异，交主会话同步配置和代码。
2. 建议 Tiled 1.12.2 固定正交图 `tiled/DuskTown.tmx`，80 列 × 45 行 × 8 px = 640×360。俯视 3/4 的透视由画稿体现。地面可用 8 px 基元组合 16/24/32 px 变体；大建筑、物件和状态可使用独立尺寸的图块对象，明确设置底部中心对齐，像素整数摆放、缩放 1、旋转 0。图层偏移均为 0，禁止无限地图、自动裁边和整图替代分层。
3. 依赖顺序：锚点核准 → 地表与建筑、道具可并行分图集制作 → 建筑和灯位锁定后制作状态差分 → 同一负责人汇入 TMX、导出、验证。保留 `reference-notes.md`、`provenance.json` 和 `README.md`，注明选稿、作者、来源、图集尺寸/间距、导出步骤和文件摘要。参考截图只供观察。

| TMX 的外部 `source` | TSX 内 `image source` | 内容 |
|---|---|---|
| `tilesets/terrain.tsx` | `../tiles/terrain.png` | 草土过渡、石板簇、石阶、花圃边、水岸、水纹、地面投影 |
| `tilesets/buildings.tsx` | `../tiles/landmarks.png` | 六设施、断桥两岸、钟楼静态结构、裂墙、大树；屋脊、主体、台基、前饰可单改 |
| `tilesets/props.tsx` | `../tiles/props.png` | 灯杆、长椅、木箱、盆栽、芦苇、围栏、不同花叶簇、街角细节 |
| `tilesets/states.tsx` | `../tiles/states.png` | 修补桥板、停/摆两枚钟、店面、灯光、获救角色，透明留边 |

路径相对引用方的目录，区分大小写，不用绝对路径。各图集内部统一格宽高和间距，允许透明补齐；规格悬殊可单独外置 TSX。不得用 TMX 内联图集或依赖工作区外的图片。地标至少分出后景、主体、前缘、接触阴影。固定图块对象的视觉层与核对用的对象层分开。

## 图层与导出矩阵

| Tiled 层（从后向前） | 成品去向 |
|---|---|
| `00_ground_base`、`01_ground_grass_detail`、`02_paths`、`03_plaza`、`04_path_edging`、`05_water`、`06_ground_shadow` | 地表、路径、水和基底阴影 |
| `07_buildings_back`、`08_buildings_main`、`09_buildings_front`、`10_props_back`、`11_props_main`、`12_foliage`、`13_lamps_and_lights`、`14_foreground_canopy` | 建筑、街具、植被、熄灯灯体、边缘树冠；与上行合为 `town_base.png` |
| `15_state_bridge_open` | `town_bridge_open.png`，覆盖断口，不留残绳悬浮 |
| `16_state_clock_stopped` | `town_clock_stopped.png`，底图只留钟室 |
| `17_state_clock_ringing` | `town_clock_ringing.png`，与停钟共用吊点、互斥 |
| `18_state_inn_open` | `town_inn_open.png`，店门、招牌、营业窗 |
| `19_state_lamps_gate_on` | `town_lamp_gate_on.png`，注意文件名 **lamp** 单数 |
| `20_state_lamps_all_on` | `town_lamps_all_on.png`，只补街灯，避免重复镇口光晕 |
| `21_state_lamplighter_rescued` | `town_lamplighter_rescued.png`，获救 NPC 及脚底影 |
| `90_objects_anchors` | 永不导出。按需拆 `interactables`、`obstacles`、`walkable`、`hud_safe`，用对象名称或字符串 `gameId` 存 CSV ID，保留 Tiled 自己的数字 ID |

对象以 `x,360−y` 写入脚底点；矩形左上角 `(xmin,360−ymax)`。障碍存原始范围，另画外扩参考，避免重复加 7。桥口条件单独注明 `town.bridge != repaired`。核对层不驱动 Unity 碰撞、事件或绘制。

## 固定导出与验收步骤

1. 在 Tiled 打开并确认无缺失引用；先向 `.agents/tmp/` 下本轮独立目录导出。显示 00–14，隐藏其余层和对象标记；导出整幅地图为图片，比例 1，关闭网格、背景色和界面辅助项。然后每次只显示 15–21 中的一个状态层，隐藏其余全部层，依上表逐一导出相同画布的透明 PNG。空白边不能自动裁掉。恢复作者视图，不把测试可见性写回源文件。
2. 检查 TMX/TSX 为合法 XML、外部相对路径逐级存在、图集可解码、尺寸/列数/间距与 GID 对应、图层及对象名称齐全。另一个干净目录仅复制 `tiled/` 后须能打开并复导相同 RGBA 像素。当前旧图目录缺 TMX 只能记录为占位；正式目录缺源文件必须失败。
3. 完整解码八张原生 640×360 RGBA；逐图记录非零 Alpha 包围盒、Alpha 极值、非透明像素量和内容摘要。底图不得漏底，状态图必须有透明背景与有效内容；同尺寸不代表对齐，按图集放置坐标与实体位置复核包围盒，允许新轮廓与旧图不同。浅色和深色底各看一遍边缘、刀口和灯光；无白边、底色块或额外孤点。
4. 模拟 Unity 顺序 **base → bridge → stopped 或 ringing → gate → all → inn → rescued**，避免依 Tiled 编号把旅馆盖在灯下。默认、修桥、修钟分别叠普通通关镇口灯或隐藏全灯与获救人，并交叉检查营业层；只有符合玩法的状态才作实机证据。导出 `town_preview_1280x720.png`（默认合成图，最近邻 ×2）和审查图，不混入八张运行资源。
5. 比对锚点、可站位置与 HUD；尤其检查断桥东岸、钟楼东侧、山门柱间和旅馆下方裂墙。记录错位与差异，不自行改碰撞。通过后由主会话备份旧图，保留 `.meta` 匹配原路径接入 `Assets/Art/World/DuskTown/`，按接入契约执行导表、回归、Play Mode 与独立构建检查。
