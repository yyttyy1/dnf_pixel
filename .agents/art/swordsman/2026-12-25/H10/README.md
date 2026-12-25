# H10 · 回风守 D ｜ 2026-12-25

[姿势条](poses.png) · [原速](guard.gif) · [四倍慢放](slow.gif) · [原尺寸](native.gif) · [左右剪影](silhouettes.png) · [双向回放](silhouettes.gif) · [双向慢放](silhouettes-slow.gif) · [去头俯视与正面](views.png) · [邻帧叠图](onion.png)

按 `docs/美术并行排期与提示词-v1.md` H10 的提示“立剑抢挡、持守、卸力复位，站姿不靠光盾才能读懂”设计。项目原创剑士，固定正交相机、双手一柄、无特效。待用户审姿；未清稿、未输出换装件、未接 Unity。H7 首帧认可后再决定扩帧。制作约 18 分钟，无外购、外部素材或新增费用。

| 技能时间 | 判定 | 设计与回放 |
| --- | --- | --- |
| 0–150 ms | `perfect` 精准 | 首帧已抬剑，压低重心，80 ms 立剑。 [原速](segments/perfect.gif) / [慢放](segments/perfect-slow.gif) |
| 150–310 ms | `guard` 基础 | 胸肩后移，回肘持守，剑身仍在身前。 [原速](segments/guard.gif) / [慢放](segments/guard-slow.gif) |
| 310–410 ms | `recovery` 无格挡 | 降柄复位，双手仍持剑。 [原速](segments/recovery.gif) / [慢放](segments/recovery-slow.gif) |

[trace.ps1](trace.ps1) 用本机 PowerShell 7 调用 `Assets/Scripts/Combat/*.cs`、`WorldDefinition.cs` 与 `Assets/Data/CombatConfig.json`，按真实 120 Hz 验证。[ticks.csv](ticks.csv) 中 `air` 指未遇袭的空挡；抛石房第 93 tick 来袭，正面第 5 / 26 个施放 tick 分别 `PerfectBlocked` / `Blocked`，HP 100，X 280。背向或第 41 个施放 tick 已收招则 `PlayerHurt`，HP 78、X 246。背向起手、受袭当次转正也能精准格挡。MP 初始已满，+25/+10 来自 `BattleSimulation.ReceiveEnemyHit` 代码，非本次实测净增。格挡不含攻击命中事件。

`Config/Animation.csv` 三段按 150/160/100 ms 导出。第 18 个施放 tick 的精准进度实测为 0.99999994；第 19、38、50 个 tick 依次读到 `guard`、`recovery`、`None`。接入取当前 `SegmentId` 和段内 `ActionProgress`，不从 GIF 帧号推断判定。左右剪影整帧镜像，对应规则 `Facing`，不演示三维转身；无反击、移动或退步根偏移。遇袭、命中反馈由规则和后续表现接管。

## 复现和检查

`guard.py` 调用 `../horizontal-draw-v2/model/v03/build.py` 同一套骨架、网格和相机。从 `action/v04/pose.py` 取 249 ms 两腕相对掌心的剑局部偏移、纯时序插值函数与起始脚位约定。肘极点各在躯干本侧，单独摆出防御动作，腕、护手与剑身刚性共转。立剑看剑轴仰角，普攻平刃横扫不适用于防守。项目形象来自 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png`；输入哈希及 11 个设计时刻见 [source.json](source.json)。

- [guard.blend](guard.blend) 是可编辑的 42 骨、140 网格副本，115 个控制采样；1000 fps，帧号即毫秒。[frames.csv](frames.csv) 列 17 个正时长姿势和 410 ms 双手低持出口。非闭环，首帧已准备好抢挡；单手 Idle 进出过渡未制作。`render/` 是 Blender 原片，`native/` 和 `silhouettes/` 为 256×192 真透明图，地面基准 (128,179.5)，32 PPU，镜像的连续坐标为 x′=256−x。[playback.json](playback.json) 记录全部 GIF 回读时长。整段 GIF 允许合并相同画面，270 与 310 ms 共用姿势，分段时钟以表为准。
- [samples.json](samples.json) 为重开 `.blend` 后逐毫秒读回的 411 姿世界坐标（前、右、上）、屏幕锚点、肘腕膝折角（直为 0°）及网格检查。[checks.json](checks.json) 统计双掌接柄，空间误差最多 0.003604、主视 0.002339 px，支撑脚跟和前掌最大误差 0.000018；实体剑 79.999980–80.000037，离地至少 36.4555。80 ms 剑轴 85°，270 ms 79°，410 ms 26°。收招主视副手被部分遮挡，去头俯视可看清双握。
- BVH 检测剑与全身（允许柄与掌指接触）、双臂之间、臂与头及下身、前臂/手/肘与躯干、两腿间膝与靴等表面，未检出异常穿插。排除肩球/上臂和躯干连接、同臂关节、相连衣裤等；不代表每两个采样之间或任意切换状态都无碰撞。首轮发现收招右护腕碰左指、前送过度上臂触下巴；已调整卸力时右肘、握点高度与仰角。

工程根目录运行（覆盖本包生成物；已用 Blender 5.3.1 限 2 线程、Python 3.13、Pillow 13 和微软雅黑）：

```powershell
$h10 = '.agents/art/swordsman/2026-12-25/H10'
pwsh -NoProfile -File "$h10/trace.ps1"
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$h10/guard.py" -P "$h10/readback.py" -- --check --render
python -B "$h10/preview.py"
```
