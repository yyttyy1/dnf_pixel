# H6 · 受击与回正 v03 ｜ 2026-12-25

无特效 3D 姿势研究稿，待主会话与用户审阅。任务依据为 `docs/美术并行排期与提示词-v1.md` 的 H6：摆出受击、反折、稳住、回正和战败定格，区分恢复与重试。使用项目现有剑士，未制作像素五分件或接入 Unity。未新增付费；原制作会话中断，完整工时未记录。

先看 [原尺寸 360 ms](hit.gif)、[放大](hit-4x.gif)、[四倍慢放](slow.gif)、[姿势条](poses.png) 和 [动作衔接](transitions.png)。[位移示意](rule.gif) 并排展示实测左退和镜像演示，含前后停留共 1300 ms；只有左退来自本次实测。[邻帧叠图](onion.png) 与 [三视图](views.png) 用于检查脚底和持剑关系。

## 播放依据

`trace.ps1` 用 PowerShell 7 的 `Add-Type` 在内存编译 `Assets/Scripts/Combat/*.cs` 和 `Assets/Scripts/World/WorldDefinition.cs`，加载 `Assets/Data/CombatConfig.json`，实跑 `BattleSimulation.StartRoom(1)` 抛石房。[ticks.csv](ticks.csv) 有 8 个场景、230 行数据；`source_tick` 为脚本循环编号，`tick=0` 是本场景记录的受击或格挡当次。复跑后文件 SHA-256 仍为 `97d02e497d75f719a11e144c60b90fc742169e20cda4760cd6e3e6f17224bf18`。

| 场景 | 观测与播放建议 |
| --- | --- |
| stand / wall / turn | 普通受击当次 `PlayerHurt`：HP 100→78，X 280→246；贴左墙 X 68→68。仅使用规则已结算的位置，动画根偏移始终为 0。转向场景第 15 个后续 tick 已转左，X 仍为 246。 |
| 非致命受击 | `HurtMs` 当次为 360，第 43 个后续 tick 余约 1.67，第 44 个归零。120 Hz、无顿帧时归零观测点约 366.67 ms。姿势按 `360 − HurtMs` 采样，归零就交回当前动作；不要给 360 ms 素材额外补帧，或把 44 个 tick 写死为播放条件。 |
| attack / jump | 普攻计时未取消，硬直结束时还在收招；空中仍高 15.85 px，继续由规则提供高度。图中仅示意原动作与时序，不能用地面受击覆盖双手横斩或强制落地。混合方式待审。 |
| guard / perfect | 分别只触发 `Blocked`、`PerfectBlocked`，无 `PlayerHurt`，不播此段。 |
| defeat | 第 651 次循环 HP 12→0、X 144→110，同次 `PlayerHurt` 后 `Defeated`，战败优先定格。652 次仍为 `Defeated`，时钟冻结、`HurtMs=360`。653 次脚本主动 `RetryRoom()`，直接返回 `Fighting`、HP 100、X 280、`HurtMs=0`、动作 `None`。重试时机由脚本指定，不是自动复活；没有倒地起身规则。 |

## 姿势与来源

[hit-v3.blend](hit-v3.blend) 可编辑，后台重开确认 1 套骨架、42 骨。时间标尺 1000 fps，帧号即毫秒，片段 0–359，360 为待机接点，400 是片段外战败静帧。`hit.py` 只读调用 `../horizontal-draw-v2/model/v03/build.py` 的骨架与固定正交相机；右手持剑，左手自由，反折后屈膝承重再回正。模型脚本 SHA-256 见 [checks.json](checks.json)。

- `render/` 主视 1024×768；`native/` 为 27 张 256×192 透明图，包含 26 张计时采样和 1 张战败图。LANCZOS 缩放，统一脚底原点 (128,179.5)，32 PPU。首末 RGBA 相同，透明边完整。`frames.csv` 的 10 个正时长姿势合计 360 ms，另列待机接点与战败；`samples.json` 保存 0–360 ms 每 5 ms 的 73 组坐标和战败 1 组。
- 原制作者的 [几何检查](checks.json) 对动作每 1 ms 解算、每 5 ms 检查 Blender 姿势，另验战败。最大脚底漂移约 0.000022，主握点误差约 0.00313，剑网格离地至少 3.343 模型单位。除允许的握柄接触外，抽样未检出剑与人体网格相交；未证明采样之间连续无碰撞。本次复核重开源文件与回读产物，未重烘焙。
- [衔接图](transitions.png) 的走路起点取 `../walk-v3/render/start-000.png`，跳跃取 `../jump-v3/render/` 的 140、280、360、500 ms 邻近姿势，按实测相对 tick 0、18、27、44 的高度摆放。横斩已换用 `../horizontal-draw-v2/action/frames/main/` 的 104、249、340、472 ms，首末两张分别近似技能时钟 100 和 466.67 ms。该版 `pose.py` SHA-256 为 `901a03c7103a2e2dc635bf612c62b4bcb78a5a168402fe0f5eb4d73bde94dcdb`，与 `rig-check.json` 一致：平刃翻转 90°，前脚小步 5 单位，520 ms 右收 +100°。图示在硬直结束截断，472 ms 约 +99.75°，没有把 520 ms 终姿提前。13 张合成源的哈希见 [review-checks.json](review-checks.json)。

## 本机复验

从 `D:/dnf` 运行。使用本机已有 PowerShell 7、Python 3.13、Pillow 13、微软雅黑与 Blender 5.3.1。先核对来源，再跑规则；源图变更应先审新版本。`trace.ps1` 会更新本目录的 `ticks.csv`。

```powershell
$h6 = '.agents/art/swordsman/2026-12-25/hit-v3'
$report = Get-Content "$h6/review-checks.json" -Raw | ConvertFrom-Json -AsHashtable
foreach ($entry in $report.transition_inputs.GetEnumerator()) {
    if ((Get-FileHash "$h6/../$($entry.Key)").Hash -ne $entry.Value) { throw "来源已变化：$($entry.Key)" }
}
pwsh -NoProfile -File "$h6/trace.ps1"
Get-FileHash "$h6/ticks.csv"
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --disable-autoexec "$h6/hit-v3.blend" --python-exit-code 1 --python-expr "import bpy; s=bpy.context.scene; print(s.render.fps,s.frame_start,s.frame_end,[(m.frame,m.name) for m in s.timeline_markers])"
```

仅在需要重制时执行下面的命令，会覆盖本包同名文件。第一行重建姿势、采样、检查和 Blender 源，第二行由现有渲染与规则记录重出预览、衔接图和检查表。只刷新预览可跳过第一行。

```powershell
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P "$h6/hit.py" -- --capture
python -B "$h6/review.py"
```
