# 暮铃镇 · Tiled 定位与导出检查

打开 [DuskTown.tmx](tiled/DuskTown.tmx) 编辑现有脚手架；看[核对图](layout-guide.png)和[检查报告](layout-report.md)核对布局。**构图尚未选定。** 现有环街占位只供诊断。`14` 前景和 `15–21` 状态槽均为空，四张图集均标记 `placeholder=true`，禁止当作正式美术接入。

## 复跑

本机实测 Windows、Python 3.13.2、Pillow 13.0.0、Tiled 1.12.2 及其自带的 `tmxrasterizer.exe`。从仓库根目录执行：

```powershell
$scaffold = '.agents/art/maps/dusk-town-rework-v1/tiled-scaffold'
python -B "$scaffold/check_scaffold.py"
```

命令在脚手架内建临时目录，读 `Config/WorldArea.csv`、`WorldInteractable.csv` 及 M3 源码核对几何；用 Tiled 自身解析和导图，逐格比对，并把仅含 `tiled/` 源的副本移到另一目录再导出比像素。退出时清除临时副本。成功以 `PASS scaffold checks` 和退出码 0 为准。

- 本机安装目录不同，追加 `--tiled-dir 'D:/Tools/Tiled'`，目录应同时包含两个 EXE。
- 增加 `--keep-diagnostics`，在同目录的 `diagnostic-export/` 保留八张 PNG，重复执行会覆盖同名诊断产物。此目录已在本地规则中忽略。
- 有意改动并核准差异后，追加 `--record` 重建报告、核对图和 `provenance.json` 中登记文件的摘要。绘图依赖 Windows 的 `msyh.ttc`、`msyhbd.ttc`，默认核对无需字体。校验固定当前 M3 的 1 px 连通基线和源码片段；若规则或源码写法变化，先复核契约。

## 复现单个状态层

在上一步保留诊断目录后，可直接调用 Tiled 随附的光栅化工具。例如镇口灯对应 `19_state_lamps_gate_on`，文件名使用 **lamp** 单数：

```powershell
& 'C:/Program Files/Tiled/tmxrasterizer.exe' --no-smoothing --ignore-visibility --hide-object-layers --show-layer '19_state_lamps_gate_on' "$scaffold/tiled/DuskTown.tmx" "$scaffold/diagnostic-export/town_lamp_gate_on.png"
```

当前脚手架以整幅 640×360、默认 1 倍、无平滑导出。底图只取 `00–14`，用 15 个 `--show-layer` 传入精确层名；七张状态图逐张只取一层。`--ignore-visibility` 配合明确的层白名单，使隐藏的状态层也能独立测试。`--hide-object-layers` 排除所有校核对象。测试标记仅加到临时副本，输出诊断图不含测试格。Tiled GUI 复核时可展开右侧图层，分别显示隐藏的 `90_objects_anchors`、`obstacles_raw`、`obstacles_expanded7`、`hud_safe`、`walkable`，关闭时不写回测试可见性。

## 判读与后续

核对图中圆心是交互中心，虚线圆是 40 px 候选边界，只有严格小于半径且最近时才触发；绿色小方点是最近可达站位。障碍外围细线表示外扩 7 px 后的可贴边位置。红色按建筑占位格统计，并非从贴图 Alpha 推算碰撞。HUD 直接按 GUI 坐标除二，无需再翻转。

正式制作时另起[蓝图](../production-blueprint.md)规定的 `../tiled/`。须替换图集、按选稿重排建筑，校验真实 Alpha、地标接触点与七个非空状态；如改用图块对象，应显式保留视觉对象层，不可照用本脚手架的全局 `--hide-object-layers`。按[接入契约](../../../../../docs/暮铃镇地图接入契约-v1.md)以底图、修桥、停/摆钟二选一、镇口灯、全街灯、旅馆、救人顺序合成，再做 HUD 与游戏回归。此工具只验现有空槽脚手架。
