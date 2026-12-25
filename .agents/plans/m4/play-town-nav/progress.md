# M4 暮铃镇 v02 · 步行和镜头候选

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。已在本人临时目录完成 C# 离线验证。交付 [TownWalkV02.cs](TownWalkV02.cs) 和 [apply.py](apply.py)，未接入正式工程或现有试玩包。只读复用 [nav-v02](../../../art/maps/dusk-town-rework-v1/production-a/nav-v02/nav.json)、[stroll-v02](../../../art/maps/dusk-town-rework-v1/production-a/stroll-v02/src/game.js)、[camera-v02](../../../art/maps/dusk-town-rework-v1/production-a/camera-v02/src/lens.js) 和 [layers-v02](../../../art/maps/dusk-town-rework-v1/production-a/layers-v02/progress.md) 的坐标与规则。

## 供唯一汇合者接入

- `apply.py` 的 `install(scripts)` 接收 `Project/Assets/Scripts`，只独占新建 `Adventure/TownWalkV02.cs` 并返回路径。限定 `.agents/tmp/m4-play-town-nav/` 自测副本及预留的 `.agents/tmp/m4-play-world-join/Project/Assets/Scripts`；后者本次没有写入。检查真实目录和独立 `M4Game.cs`、`Campaign.cs`，拒绝其他组、上游、正式工程、原包和覆盖。只装此文件，勿复制测试探针。
- 同模块 `broken, repaired = red_masks()` 只读校验并解码原 PNG，返回两份顶行优先的红通道 `bytes`（各 1,327,104 字节）。由汇合者写到新私有项目中两个独立的 `.bytes` 资源，Unity 用 `TextAsset.bytes` 传构造器。不要传 PNG 编码、Alpha、带行填充的 RGBA，也不要再翻转。原 PNG 的 SHA-256 前缀为 `821460c9538f / 22558eee1994`，解码后为 `a0b220be3c0d / 17babeb2e64c`。构造器借用只读数组，勿覆盖。
- `DnfPixel.Adventure.TownWalkV02(byte[] brokenRed, byte[] repairedRed)`；`Reset()` 出生或回城 `(720,728)`。`X,Y` 为左上原点、右下正向的世界 `double` 脚点。`bool Move(double dx, double dy, bool bridgeOpen, bool blocked)` 返回是否实际移动；`dx,dy` 直接接动作组已换算的位移。按总长度拆成每步 ≤1 px，先 X 后 Y，碰撞先拒绝出界、再向下取整，严格取红通道 255；图中已含足距。只传 `game.TownVisualState.BridgeOpen`，修钟与未修都为假。
- `string Nearby(bool hidden)` 传 `game.TownVisualState.ClueHidden`，只隐藏 `cracked_wall`。按原表顺序取最近 `d² < 1600`，等距保留前者；返回九点 ID 或 `null`。暂停、菜单、设置或确认框打开时停止推进动作，调用 `nav.Move(0, 0, state.BridgeOpen, true)`；此时不移动且不提供新交互。关窗时即使没走动也先调用相同方法传 `false` 解冻。确认中的地标由调用方在开窗前保留。
- `var f = nav.Lens;` 每次取同一快照，`f.X,Y` 是 640×360 世界裁窗左上角（0..896，0..504），`f.FootX,FootY` 是窗内脚点。先把世界坐标按浏览器规则取最近整数（半像素向上），再裁窗。所有 1536×864 图层共用同一窗口，桥面显示与通行共用同一修桥状态。此类不管输入、速度、动画、时钟、资源写入、修复或存档。

## 验证

在仓库根运行 `python -B .agents/plans/m4/play-town-nav/verify.py`，依赖 Pillow、Node、PowerShell 7 和只读 `m4-play-build/Project` 的两份源文件。每次生成独立测试副本。本次 [测试目录](../../../tmp/m4-play-town-nav/run-a11ee7fd82a04b68b6688ba3b136493f/) 的 `trace.txt`、`routes.txt` 为本地重放输入。C# SHA-256 前缀 `e11099aed6f3`。

- [verify.py](verify.py) 校验安装及重复安装、越界路径拒绝；按红通道独立四邻搜索，断桥 315,821、修桥 319,778 个可走点全部连通。两态九处接近点最短步数与 [validation.json](../../../art/maps/dusk-town-rework-v1/production-a/nav-v02/validation.json) 一致，压成长直段后实际驱动 C#，18/18 均取得正确 ID，裂墙可隐藏，其他八处保留。
- [trace.cjs](trace.cjs) 在 Node 内执行上游动作、行走和镜头原函数，按 [Edge 记录](../../../art/maps/dusk-town-rework-v1/production-a/stroll-v02/checks.json) 的按键和时长复走，48 段终点、碰壁和 12 次交互全部匹配。再用 PowerShell `Add-Type` 编译安装后的类与 [WalkProbe.cs](WalkProbe.cs)，逐次核对 2,873 次原始位移和 250 次额外斜移，移动结果、双精度脚点、裁窗、窗内脚点、附近 ID 全等。未修与修钟均停在 `x=244`，修桥可过；另按原西岸折线到 `(42,466)` 原路返回。
- 严格 40 px 排除与半像素内收、向下采样、长步不穿越、镜头四边、弹窗冻结与静止解冻已过。未启动 Unity，未验证实际资源装载、图层渲染、输入接线、真人手感或整包；留待汇合。未改其他组、上游、玩家档、回执或 Git 提交。

token 用量或压缩阈值不可读取，无法精确判断 90%。本包仅作局部交接，项目记录由协调组处理。
