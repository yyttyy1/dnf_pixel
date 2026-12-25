# H8 · A 追斩｜v01 · 2026-12-25

项目原创三维姿势预演，待看图。动作意图：接住普攻命中后的惯性，双手同柄压到右下，后脚蹬出，前脚落地后从右向左斜切，肩胯刹住，再落剑回到低位。未画正式像素帧、特效或换件蒙版，未接入 Unity。

先看 `combo.gif` 与 `combo-slow.gif`（原速 / 四倍慢放，上排空地、下排贴墙），再看 `main.png`、`top.png`、`top-clear.png`、`onion.png`。`comparison.png` 是空地与贴墙命中时的定格。`combo.apng`、`combo-slow.apng` 提供准确时间；`pose.apng`、`pose-slow.apng` 为纯 A 的主视与去头俯视同步检查，固定原点，无顿帧。GIF 为方便展示，10 ms 量化，原速合并短帧。APNG 以 1/2000 秒编码，浏览器对短帧的显示可能取整。每轮片尾单独停 650 ms，切回首帧只为重播。

## 来源和分工

- 任务：`docs/美术并行排期与提示词-v1.md` H8；等 H3/H4 可复用后只做低身突进、斩击、制动。来自项目自有 `../horizontal-draw-v2/model/v03/build.py`、`../horizontal-draw-v2/action/v04/{animate,pose,view}.py`；前导片段为 v04 原渲染 `frames/main/{235,249,260,270,285}.png`。H8 控制键和斜切为设计动作，无外站素材、无视频采样、无新增费用。原件只读，指纹见 `readback.json`。
- `chase.blend` 直接打开可改双手目标、剑、脚、肘膝极点和身体控制器。Blender 帧号 = 2 × 毫秒，0–760，257 为接触帧。单位与 v04 相同：+X 前、+Y 自身右、+Z 上（导入 Blender 时 Y 取反）；固定 256×192 正交相机，主视脚下原点 (128,179.5)，顶视原点 (128,96)。`frames/main/` 为 3 倍渲染，`frames/top/` 和 `frames/clear/` 为 2 倍完整和去头俯视，`frames/native/` 为 256×192 主视缩样，均透明。近轴处剑尖会因透视缩短，勿依据主视图伸长实体剑。
- `timing.csv` 是 26 姿表，`source_frame` 对应 Blender 帧；`contacts` 为左右鞋底离地低于 0.01 的判定，`flight` 表示两鞋均短暂离地。`root_offset` 是游戏根相对原点的增量，全零；`pelvis_xyz` 是骨盆的局部位移坐标，`grip_L_xy`、`grip_R_xy`、`guard_xy`、`tip_xy` 为主视逻辑像素。380 ms 是零时长终点。`playback.csv` 为合成预演时间和规则坐标，包含顿帧，不作技能表。

## 时序与边界

按 `Config/{Animation,Skill,SkillSegment,SkillEvent}.csv` 与 `Assets/Scripts/Combat/{BattleSimulation,SkillTimeline}.cs`。X 249 ms 命中，示例完整停 70 ms，取 X 300 ms 接 A 0 ms，命中后经过 51 ms 动作时间，小于 450 ms 窗口。只展示这一处衔接。前导从 X 235 ms 开始，跳过 v04 问题起手。X 235–285 ms 抽检发现右上臂贴入下颌，已反馈上游；原渲染仅作前导，未改 X，未把它算成 A 的无穿插验证。

A 段为 90 / 110 / 180 ms，名义接触 90 + 0.35 × 110 = 128.5 ms。`BattleSimulation.AdvancePlayer` 进入 strike 时沿 Facing 一次 +90 px 并限制脚底 X 在 [68,1126]。回放右向，空地 480→570，贴墙 1112→1126，固定在上限的 1126→1126 另列于表。虚线是脚底上限，剑可越过。两排使用同一张透明帧，位移只在演示规则的外层合成时加入，绝不写回动画。追斩命中由规则另停 55 ms，A 纯动作 380 ms，连段示例总时长为前导 65 + 70 + 380 + 55 = 570 ms。以双方均命中为示例，未模拟目标或判伤；不是 120 Hz 实机录屏，实际接入时以 Tick 和取消时机为准。

## 复现

本机 Blender 5.3.1 后台双线程、Python 3.13 / Pillow；设计过程中试调手腕、肘膝和左掌可见率，最终一轮生成、重开检查、出图与组片约 40 秒。在 H8 内运行以下命令会重建本版输出，改稿请先复制包。`fit.py` 是可选试摆工具，不参与交付重建。

```powershell
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P bake.py
& 'D:/Blender Foundation/Blender 5.3/blender.exe' -b -t 2 --factory-startup --disable-autoexec chase.blend --python-exit-code 1 -P readback.py -P render.py
python -B preview.py
```
