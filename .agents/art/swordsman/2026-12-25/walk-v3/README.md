# H4｜走路 v03（2026-12-25，动作研究稿，待审）

先看 [四帧主视与俯视](poses.png)、[原速](walk.gif)、[4× 放大](walk-4x.gif)、[密采样](motion.gif)、[左右起停](start-stop.gif)。以项目 IdleV2 开始，剑士由右手斜垂转为双手低持，向前迈进；胸肩与髋反扭、支撑脚由鞋跟滚至前掌，收住后左手松开回待机。设计动作，无视频时间码，无光效。主视面向右，R 为近侧右脚（绿），L 为远侧左脚（橙）。反向只在停住时切换整张图的左右翻转，未制作原地 3D 转身。

## 输入与复现

只读 `.agents/art/swordsman/2026-12-25/horizontal-draw-v2/model/v03/build.py` 的同一套 v03 骨架、网格、相机、材质、双手腕偏移、IK 与网格检查，不复制人物定义。构建用版本 SHA-256 见 [checks.json](checks.json)。形象源 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png`，其 y=120 是剑尖，近/远鞋底约 116/115。128×128 叠到固定 256×192 画布需平移 (+64,+64)，地面中心 (128,179.5)，下方留 12.5 px；切勿把剑尖读成脚底。32 PPU，模型 1 单位约 1 逻辑像素。相机与遮挡从母版取得。只用本项目素材、已有 Blender 5.3.1、Python 3.13 与 Pillow；使用 pixelcore 的世界接地与整倍预览检查方法，未带入第三方角色、网络素材或新增付费。脚本原型与验证约 15 分钟，非清稿工时。

复现提示：按 `docs/美术并行排期与提示词-v1.md` H4 交同一白发剑士的左右脚循环，按战斗速度核对接触，分开展示四帧、连续 IK、起停与反向；不改运行时。工程根目录 PowerShell 逐行运行：

```powershell
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P .agents/art/swordsman/2026-12-25/walk-v3/walk.py -- --capture
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P .agents/art/swordsman/2026-12-25/walk-v3/audit.py
python -B .agents/art/swordsman/2026-12-25/walk-v3/preview.py
```

[walk-v3.blend](walk-v3.blend) 可独立重开，循环 100 fps 的 1–44 帧，第 45 帧仅供闭合检查。起停控制器与循环在 [walk.py](walk.py)，未把启停段写入循环。原始 RGBA 主视与顶视在 `render/`，游戏画布透明四帧在 `frames/`，只做统一 BOX 采样，放大用最近邻。另有 [原尺寸剪影](native-strip.png)、[前后邻帧](onion.png)、[1/4 速](slow.gif)、[起停条](transition-strip.png)。这些是可编辑 3D 动作底稿与渲染图，未画正式像素、未导五件清稿、未接入 Unity。

## 时钟与接地验收

- `Config/Animation.csv` 已核对 [frames.csv](frames.csv) 四个名字和 4×110 ms：0 右跟落地、110 右脚承重左脚经过、220 左跟落地、330 左脚承重右脚经过，440 首帧只做回归。`Hero.prefab` 现待机实际为 6 个时长 0.70/0.18/0.40/0.07/0.11/0.22 秒，未与表中 4×200 ms 拼接。起停各 340 ms 是试摆，连续演示含前后小踏步与过渡距离 43.2/41.4 px，不可直接给玩法添加时间或位移。
- [samples.json](samples.json) 每 10 ms 存相对根的 X 前、Y 右、Z 上坐标、实测投影、接触脚跟/前掌的世界落点和检查用根位移。剑 −10 / ±4 / +9 / +70；步行剑尖最低 17.706 单位。实测 1,123 个逐毫秒控制姿势、115 次 Blender IK/网格采样；最大水平世界接触漂移 0.000016、网格最低点误差 0.000013、IK 误差 0.004399、髋踝最远 34.625 < 35。重开 `.blend` 回读 1/12/23/34/45 帧支撑点，0/440 原始 RGBA 完全一致。每 10 ms 用母版 BVH 检测剑对角色，剔除手掌手指握柄后异常相交 0 对，见 [survey.json](survey.json)。未验证所有关节之间的自相交或任意帧即时打断。
- [行进对照](contact.gif) 上排严格每 110 ms 取样且显示位置同步定格；下排按 20 ms 采样连续运动。两次循环均按 `BattleSimulation.cs`/`TrainingRoom.cs` 横移 290 px/s，共 255.2 px。支撑脚是由模型算出的世界接触，实际画面坐标做整数取整，容差 1 px。四张静图直接贴在每秒 290 px 的连续根上，每张定格内会滑最多 31.9 px；上排的锁脚代价是明显的位移台阶。接入时建议按真实位移驱动采样相位并保留下肢补间；不要对逻辑根重复加位移或叠 `CombatSliceView` 的程序上下浮动。
- [纵深反例](depth-check.gif) 实测逻辑：战斗 170 px/s，即 18.7 px/帧；直接搬侧身帧会同时横滑 31.9 px、纵滑 18.7 px，需单独步幅与纵深支撑映射。`WorldService.cs` 城镇 112 px/s、纵深 ×0.68，`M3TownGame.cs` 缩放 0.44，城镇每帧横移 12.32 px，相同战斗步幅缩放后为 14.036 px，不能直接沿用。上述情况只做诊断，未宣称纵深或城镇无滑步。H7 首帧和步幅观感通过后再决定清稿。
