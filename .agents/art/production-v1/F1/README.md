# F1 v01 · 2026-12-25 · 剑士动作附着光，候选待审

先看 [开关、双向与分层](review/switch.png)、[五姿条](review/poses.png)、[邻帧叠图](review/onion.png) 和 [转向定格](review/turn.apng)。前四行用项目三维动作底稿。末行 H7 315 ms 只比对**旧视向试稿**的握点和刀尖，未改人物。H3 v05 动作已选，F1 独立待审，未做新版侧身人物、扩帧、Unity 接入或实机验收。

| 招式 | 光层区间 ms，右端不含 | 选帧对数 | 关／开并排，左关右开 | 事件 / 命中停 ms |
|---|---|---:|---|---|
| X 普攻 | [210,350) | 13 | [原速空挥](review/X-native.apng) · [4 倍慢放](review/X-slow.apng) · [命中](review/X-hit.apng) | 249 / 70 |
| A 追斩 | [90,216) | 11 | [原速空挥](review/A-native.apng) · [4 倍慢放](review/A-slow.apng) · [命中](review/A-hit.apng) | 128.5 / 55 |
| S 破势 | [235,420) | 12 | [原速空挥](review/S-native.apng) · [4 倍慢放](review/S-slow.apng) · [命中](review/S-hit.apng) | 343 / 90 |
| D 回风守 | [0,310) | 12 | [原速空挡](review/D-native.apng) · [4 倍慢放](review/D-slow.apng) | 无 |

原速分别 520、380、600、410 ms。APNG 按 1/2000 秒编码，播放器可能对短帧取整；循环只供重看。邻帧图橙为前一姿，蓝为后一姿。转向图以每 600 ms 切 Facing 检查同一帧，两行 X/A、S/D，非动作时长。

[连招](review/combo.apng) · [慢放](review/combo-slow.apng) · [定格](review/combo.png)：H8/v02/playback.csv 的 X 235–285 取 H3 v05，X 300 切到 A 0，不双停。三排空地、近墙、顶墙，位移 +90、+14、0 px，左右镜像；A 90 ms 仅移动整组一次。两招均命中的预览合计 570 ms。水平细刃弧绕腰通过，350 ms 清净，露出 362 ms 正对镜头的缩投和 490–520 ms 自身右腰 +100° 低收。追斩两条余刃跟随本地既有剑姿，破势沿逐毫秒剑尖轨迹加厚，回风守在 150 ms 缩盾、310 ms 撤光。空挥只留随刃光，无命中火花；普通挡、精准挡、打断和霸体结果由 F2 单独处理。

## 映射与复核

`layers/{X,A,S,D}-{back,front}.png` 是八张透明 RGBA 纯特效图集。按 [timing.json](timing.json) 的 `rect=[x,y,w,h]` 从左上切，`null` 隐藏两层；单格 256×192，32 PPU，保持 H7 底中 (128,192) 对齐，勿按鞋底重裁。按当前段和段内时间选 `ms ≤ 动作时间 < ms + hold`；可用 `segment_ms`，不按渲染帧数或墙钟推进。顿帧保持该帧，取消或切招立即撤层。顺序后层→人物→前层，用同一原点和实时朝向。连续坐标 x′=256−x，像素下标 x′=255−x。`root_offset` 是上游原始字段，勿把局部姿势再加一次。

[anchors.csv](anchors.csv) 109 行含零时长终点，`main/off/guard/tip` 为双握、护手、剑尖。[源指纹](inputs.json) 路径相对工程根。输入在 `.agents/art/swordsman/2026-12-25/`：X 用 `horizontal-draw-v2/action/v05/timing.csv` 和 `readback/samples.json → samples[ms].game`；H7 `poses/anchors.json` 四点与 X 315 取整完全一致。A 取 `H8/timing.csv` 主右副左，`source_frame=2×ms`；S 用 `H9/frames.csv` 与 `samples.json → ms[t].game.Tip`；D 用 `H10/frames.csv`。均为项目原创试样；原始角色授权与发布审查沿用上游状态。按 `docs/美术并行排期与提示词-v1.md` F1 独立创作，`source/light.mjs` 只读调用项目自带 pixelfx MIT 核心，不取用示例角色和配方。检查文字用本机微软雅黑，无字体打包。Node 24.16、Python 3.13 / Pillow 13、PowerShell 7，约 20 分钟，无新增安装或费用。
工程根目录依次运行（仅覆盖 F1 生成物）：

```powershell
pwsh -NoProfile -File .agents/art/production-v1/F1/source/trace.ps1
python -B .agents/art/production-v1/F1/source/build.py
python -B .agents/art/production-v1/F1/source/check.py
```

`ticks.csv` 是 C# `SkillTimeline` 在真实配置下以 120 Hz 运行、分别指定命中和未命中回调的结果，未模拟目标碰撞。[checks.json](checks.json) 回读 48 对图集和回放：两向最近光像素中心至尖端最大 0.5924 px，最窄透明留边 8 px，双握各 11×11 前层全空，命中与空挥逐帧图像相同，额外停留 70 / 55 / 90 ms，D 无顿帧。正式侧身动作若更改锚点需重校。
