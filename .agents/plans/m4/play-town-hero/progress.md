# M4 · H11 城镇播放适配 · 2026-12-25

已交 [TownMotion.cs](TownMotion.cs)、[20 张成品图集清单](resources.json) 和 [apply.py](apply.py)。只适配原有 [横向动作](../../../art/swordsman/2026-12-25/motion-link-v01/controller.js)、[四套 H11 图集](../../../art/swordsman/2026-12-25/outfit-motion-v01/manifest.json) 与 [stroll-v02](../../../art/maps/dusk-town-rework-v1/production-a/stroll-v02/src/game.js) 的运动及取图逻辑，未制作或替换素材。未启动 Unity、接正式场景、构建、改键或读写玩家档。真实导航、键盘、显示与整包回归留给私有汇合。

## 汇合接口

`runpy.run_path(str(package/'apply.py'))['install'](scripts)`：传 **Project/Assets/Scripts** 目录，要求已有独立的 `Adventure/Campaign.cs`。仅用独占新建方式添加 `Adventure/TownMotion.cs`；不复制贴图、测试或改写旧脚本。白名单只有 `.agents/tmp/m4-play-town-hero/`（含其 `run-*` 自测目录）和留给后续唯一汇合者的 `.agents/tmp/m4-play-world-join/`，均须是新副本。拒绝其他工作区、路径越界、链接到外部的副本、已有构建标记、同名脚本或残留元数据。本轮只在本组目录安装自测。

`DnfPixel.Adventure.TownMotion` 无 Unity 依赖。每个角色持有一个实例，默认向右。以下为与导航组约定的调用示例，输入由宿主的改键路由和界面提供。`x/y` 为右/下正，`run` 为布尔，`look` 为外观选择，不占用物理键或更改装备数值。

```cs
// 长期保留 motion；切换外观时只重查 Look。
if (blocked) {
    motion.Reset();
    nav.Move(0, 0, bridgeOpen, true);
} else {
    motion.Advance(ms, x, y, run, (dx, dy) => nav.Move(dx, dy, bridgeOpen, false));
}
var frame = motion.Frame;
var cell = TownMotion.Look(frame.FrameId, look);
```

- `Step(double ms, int dir, bool run)` 对应 `SwordMotion.step`，`dir` 取符号。返回 `FrameId, State, Face, X, Dx, Ms, Remaining`。`X/Dx` 是原图像素累计值与本次增量；站、走、跑周期分别 1680、1200、420 ms。支撑相位才可刹步，反向收步后镜像，转向持 40 ms。`Reset()` 保留朝向，`Reset(face)` 指定朝向，均清除运动与阻挡。
- 城镇每次只调 `Advance`，它内部调 `Step`；渲染帧上限 50 ms、按最多 10 ms 分片，0 ms 可立即响应输入。按原方向归一化，纵深乘 0.68，步长乘 7/16。回调收到已缩放的逐步世界位移，返回是否实际移动。完全受阻则原地停步，同向保持时不重起；松开或换向解除。`Frame.Dx` 是最后一个原生分片的增量，世界脚点以导航对象为准，不可再累加。暂停、面板、失焦时由宿主清掉按键并停步。
- `Look(frameId, look)` 支持 0/1/2/3 或 `base/sleeve/sword/both`。用清单 `source` 加每项 `path` 读对应 PNG，文件名与 `cell.Path` 相同，按 `Page` 与外观预载。共 5 页 × 4 套、4,231,931 字节。第 0 页 2048×1152，后四页 2048×1536，格位 44–63 空缺。`X/Y/Width/Height` 给出 PNG 左上原点矩形；底部原点用 `BottomY`，按 `PageWidth/PageHeight` 换算 UV。关闭平滑，使用 Point 和原始透明通道。
- 单格 256×192，32 PPU，脚点 (128,179.5)。同网页画在 112×84，偏移 `(-56,-79)`，中心绕脚点按 `Face` 水平镜像。常量 `GroundX/Y, Scale, DrawWidth/Height, FootX/Y` 可直接取用。图集底中 (128,192) 不是脚点。

## 本地验证

在仓库根运行 `python -B .agents/plans/m4/play-town-hero/check.py`。使用 Python 3.13 / Pillow、Node、PowerShell `Add-Type` 编译安装后的 C# 与 [Probe.cs](Probe.cs)；[reference.cjs](reference.cjs) 读取原 `motion.js`、原动作 `check.js` 和城镇原 `tick` / `animate`。脚本以新目录保存对拍轨迹，不写上游。

| 读回项 | 实测结果 |
| --- | --- |
| JS 原场景与 C# Step | 392 组左右成对，353 种异姿衔接，覆盖全部 296 姿；含零时长、分数毫秒及跨周期补充场景，182,944 次 Step 的帧号、状态、方向、位置、时钟及剩余持帧均相同。 |
| 城镇 Advance | 3,884 次更新，1,751 次移动回调（含 18 次完全受阻），方向、次数、时序相同，逐轴误差不超过 1e-12。使用回调模拟通行和拒绝，未替代真实地图碰撞回归。 |
| 贴图与换装 | 20 个源 PNG 的 SHA-256 与原试玩清单一致。C# 查询全部 1,184 个矩形，经 Pillow 对照分件与蒙版重合成，逐像素一致；296 个原装格与 motion-link 单帧也一致。每步轮换外观后播放采样不变。 |
| 安装保护 | 独立副本首次成功，错误层级、`..`、Player、Library、残留 `.meta`、二次安装均拒绝，Campaign 源文件哈希未变。其他目录按白名单静态核对。 |

首次冻结清单和验证轨迹：`.agents/tmp/m4-play-town-hero/run-6q4i1dfr/{reference,regions}.tsv`。`D:/dnf`，`master` @ `ffbfc53`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；本组仅写授权目录，统一交接由协调会话处理。
