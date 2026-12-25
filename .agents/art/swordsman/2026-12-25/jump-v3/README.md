# H5 · 剑士单跳 v03 ｜ 2026-12-25

本包为无特效 3D 姿势研究稿，待主会话与用户审阅。主视朝屏幕右；角色右手单手持剑、左臂引方向，左膝先提，右腿随后收，剑顺势拖到身后，落地时降回原位。沿用项目母版外形、相机和绑定。没有使用外部动作素材、视频抽帧或生成式绘画，也没有清稿、独立像素分件、配置或 Unity 接入。实做约 12 分钟，使用本机已有 Blender 5.3.1、Python 3.13.2 / Pillow 13、PowerShell 7，无新增付费。

直接看 [放大回放](rule-4x.gif)、[原尺寸规则轨迹](trajectory.png)、[姿势条](poses.png) 和 [接地叠图](onion.png)。`local.gif` / `local-4x.gif` 仅本地姿势；`rule.gif` / `rule-4x.gif` 各帧以规则函数移动一次，影子始终在地面；`slow-4x.gif` 为三倍慢放。`move-forward.gif`、`move-diagonal.gif`、`move-turn.gif` 为前进、斜向和掉头移动跳，取真实规则每两个 tick 的位置，以约 1/2 速度展示到落地定格。演示底色和影子均另合成。

## 时间与接入边界

- `jump-v3.blend` 是独立可编辑副本，打开定位到最高点。动作 `H5 | Jump · local only · 50 fps` 有 36 个关键姿态，帧号 = 1 + 毫秒 / 20，1 输入、2 压身、4 蹬离、6 伸展、15 顶点、29 触地、31 最深缓冲、36 回到待机。`jump.py` 中的 `BODY`、`FEET`、`ARMS` 可独立改各阶段控制值。
- `samples.csv` 的 `jump` 共 28 行 × 20 ms = 560 ms。0 ms 为起始接地一瞬；规则从第一 tick 已有高度，20 ms 压身与上移重叠，没有在起跳前插入额外蓄力。280 ms 的解析高度是 48 px。560 ms 恢复双脚接地。停步时另建议 `recovery` 7 行 × 20 ms = 140 ms 作为可立刻取消的视觉回正，700 ms 是零时长闭合样本；原速 GIF 另外停留 420 ms 便于重看。移动、再次跳跃、攻击或受击应由当前规则立即接管，不能被回正锁住。H4 走路与 H6 受击的过渡未在引擎中实接。
- `native/` 是未烘焙位移、阴影或标记的 36 张原生 RGBA（256×192），`render/` 是同构图的 1024×768 透明参考。统一从 4× 用 BOX 降采样，回放放大用最近邻。沿用 H0 游戏正交相机 K=.29、H=.085，原点投影 (128,179.5)，预览以 (128,180) 对准规则脚底。与 IdleV2 128×128 的参考位置相差 (+64,+64)，并非直接按整张 256×192 底中 pivot 对齐。每帧 `root_offset=0|0`。`skeleton.json` 按毫秒列出关节、主副握点、剑尖、鞋底的 3D 坐标（X 前、Y 自身右、Z 上）及主视屏幕坐标。副握点随剑，左手为自由手。
- `Assets/Scripts/Combat/BattleSimulation.cs` 的 `JumpHeight` 按 `48 × sin(πt / 560)`；120 Hz 的 67.2 tick 在第 68 tick 首次落地（约 566.67 ms）。`Assets/Scripts/Adventure/CombatSliceView.cs` 现有占位显示还会在 `Walking` 时加 0–3 px 抬升，且回退精灵有 +13 px 偏移。使用本包原生帧时应让角色锚点取 `round(X), round(Y−JumpHeight)`、阴影取 `round(X), round(Y)`，不重复叠加走路抬升或回退偏移；遇到 `ClearPendingInput` 应立即终止空中表现。

## 实测与复验

`trace.ps1` 以项目战斗测试的 `Add-Type` 方法只读编译当前 Combat 规则，载入 `Assets/Data/CombatConfig.json`，关闭敌人 AI；仅第一 tick 给跳跃指令。`ticks.csv` 有原地、向右、向左、斜向、纵深、掉头 6 条，每条 69 行（含输入前）。起点 (280,500)，第 34 tick 约 47.99 px，第 67 tick 高约 0.45 px，纵深取整可能先看起来接地；第 68 tick `IsJumping=false`。向右到 X≈444.33，向左到 115.67，斜向到 (396.20,568.12)，纵深于 582 截止，掉头回到 X≈280。`review.py` 复核实际位移、取整、帧边、透明度、GIF 时长及闭合。

骨架只读输入为同级 `../horizontal-draw-v2/model/v03/build.py`，制作时 SHA-256 见 [rig-qa.json](rig-qa.json)。参考 `../walk-v3/walk.py` 的方向、鞋底支点和模型调用法。本包从 v03 `idle` 自动取腕偏移，未重建角色。以 1 ms 解控制值、5 ms 抽 141 个实际姿势。最大关节残差 0.000121，右掌心到主握点误差低于 0.00008，柄尾到尖端 80 单位、最大长度偏差低于 0.000026，首末原生图逐字节一致。首轮前膝被衣摆遮挡，已前送脚位；主腕改版后 20 ms 柄缠与袖口相交，已修正肘向。`mesh-check.py` 重开保存后的 `.blend` 以 5 ms 间隔检查剑与全角色三角面（只排除手掌与柄、护手的允许接触）及实际鞋底，结果 [mesh-qa.json](mesh-qa.json)：抽样无非预期相交，落地鞋底绝对误差低于 0.00001。此项不评估其他身体部件互穿或两样本之间的连续碰撞。主视斜俯下剑尖在待机时投影略低于脚线，但尖端离三维地面至少 3.13。未验证手感和最终美术偏好。

从工程根目录运行（重新生成会覆盖本包同名输出，受上游模型版本影响；仅复查现有文件可单独运行最后两行）：

```powershell
$jumpDir = '.agents/art/swordsman/2026-12-25/jump-v3'
$jumpBlender = 'D:/Blender Foundation/Blender 5.3/blender.exe'
pwsh -NoProfile -File "$jumpDir/trace.ps1"
& $jumpBlender --background --factory-startup --python-exit-code 1 --python "$jumpDir/jump.py"
& $jumpBlender --background --factory-startup --python-exit-code 1 --python "$jumpDir/mesh-check.py"
python -B "$jumpDir/review.py"
```

下一步仅在 H7 首个像素帧获选之后：沿用其色板、五件蒙版与手部修边约定，将本包 20 ms 采样中有信息增量的关键姿势按持帧表清稿。先审顶点手和柄、落地脚底及左右朝向；正式接入由主会话负责。
