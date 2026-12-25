# S3 v01 · 暮铃道场｜木桩回弹与训练反馈

2026-12-25（上海）· 独立修订样片，待主会话和用户看图；未接入 Unity。先看 [原速](review/speed.gif)、[新旧受击](review/impact.png)、[实际比例](review/scale.png)、[行动区](review/lanes.png)、[反馈](review/feedback.png)、[清场](review/clear.png)。

## 原画取舍

| 对象 | 保留 | 返修建议与边界 |
|---|---|---|
| `Assets/Art/Training/DuskDojo.png` | 600×338 RGB、暮色山脊、灯、柱廊、日光、透视板缝；中心锚。 | 只压低 y207..301 的橙色反光和落叶，见 [透明地板层](plates/floor-only.png) 与 [合成试片](plates/dojo-floor-test.png)。天际和近侧裙板与原图字节像素相同。`review/palette-test.png` 是限色实验，太阳周围有色带，不推荐。 |
| `Assets/Art/Training/TrainingDummy.png` | 64×88 RGBA、可见 63×88、底中、偏左靶心、绳结、红布、加重底座、独立脚影。 | 旧 `DrawTarget` 把整桩向同一侧最多转 −9°、整体染红。试片分底座、布尾、桩身、圆靶四层；重画四套布尾和遮挡下的木梁，桩头最大偏移 11 px，圆靶整块最多 6 px，底部 20 行不动。仅靶面短暂提亮。 |
| `Main.unity` → `TrainingGame`、`TrainingView` | 背景及木桩 GUID 与 `.meta` 相符，32 PPU、Point、无 mipmap；背景缩放 1194/600=1.99，672/338≈1.9882，角色与桩按原尺寸。 | 不强改 2× 或套用城镇 0.44。`FitCamera` 取较小显示倍率，960×540 为 0.80357，1280×720 为 1.07143；见 `review/fit-*.png` 的近邻缩放近似，窄线会有跳格。无 Unity 采样或子像素位置保证。 |
| 主角 | 现用 `Hero.prefab` → `IdleV2/hero_idle_0.png` 可见 57×112，桩高约 78.6%。 | `actionFrames: []`，走攻用位移/旋转占位。旧 +13 补偿对齐远鞋 y115，近鞋 y116 低 1 px，剑尖 y120 低 5 px。H7/scale.json 的 315 ms 是未批准比例姿势；当前 `review/actual.png` 保留检查底色，只按 1× 并列。192 高画布近鞋 y180；将来接入要处理 12 px 余量，勿直接贴底或重复补偿。 |

## 动画接口

`source/{hit_right,hit_left,reset}.aseprite` 可编辑四层时间轴；`frames/` 真透明 PNG；[时长和锚点](timing.csv) 以左上为原点，所有帧 96×96，原桩贴入 (16,8)，底中 (48,96)，32 PPU。`aim` 是可见靶心，非判定变化。`review/poses.png`、`neighbors.png`、`edges-4x.png` 为静态检查图。[慢放](review/slow.gif) 为 ¼ 速。GIF 三列是独立情境，对照用背景、文字、脚影均未烘入单帧。

- 左右命名指受力方向。新命中时锁定当时攻击方向，再按 `420 - FlashMs` 选 8 帧；不叠加现有染红和旋转。保留 `Health<=0` 时 `FlashMs>170` 的显示门槛和原退场 Alpha，影子与机关仍由视图负责。训练规则不保存靶子受力方向，需视图在命中瞬间记录。
- 249 ms 触发、12 伤害、70 ms 顿帧只由技能给。第一刀 tick 91..99 实测冻结期间 `FlashMs≈412.67` 不变；帧表 420 ms 只计主动时间。原速演示取名义 70+420 ms，另有 400 ms 比较静置；不模拟 120 Hz 首个 tick 的余量。
- `reset` 是 320 ms 布尾提案，重练调用 `Room.Reset()` 当帧恢复第一波 36/36、3 心、归零计数并撤旧圈；可立即受击。不得把清场 900 ms 间隔当重练。暂停冻结，换波按新目标重建；无重生无敌或额外硬直。

## 交给 U2 和主会话

1. 脚点范围 x=68..1126、y=424..582。桩判定为中心向上 41 的 36×82 躯干，纵深差 ≤24；第二、三波机关以脚点为中心，半径 124×44，预警 920 ms、脉冲 180 ms。第三波右桩下沿 600，距底栏 y611 仍余 11。`plates/*-warning.png` 取 tick 566，`*-wave3.png` 为手摆站位与进度，桩点按源码；灰度见反馈下排。只画与站位相关的 HUD。
2. 二波 (366,445) 用静态首帧替代行走，旧血条与角色重叠 217 个不透明像素，血条与飘字一起上移 22 px 后该例归零。建议按人物包围盒动态避让，更深纵向重叠不保证。桩本体压住人物是当前脚点排序，不应整体挪开判定。
3. [实测记录](trace.json)：tick 312..419 间场，`FlashMs` 停在 140，体与影均已隐藏，`TrainingHud.TargetInfo` 仍以正数显示末击 12。建议清场和结算时撤伤害字，保留战斗中的正常飘字。`clear.png` 为逻辑状态的局部复现，不是实机截帧。

## 来源与复现

提示：按 `docs/美术并行排期与提示词-v1.md` S3「保留可用原稿，修订只做独立样片」，具体约束见 [DECISIONS.md](DECISIONS.md)。取项目自制 `training/2026-12-23-dusk-dojo-v1` 两图、只读训练源码和 2026-12-25 H7 标尺/调色板/比例检查图，详见 [输入及产物哈希](checks.json)。无外部美术；仅检查图调用本机微软雅黑，未分发字体。Python 3.13.2、Pillow 13.0，取项目 Aseprite 写法扩展多帧压缩 cel；本地制作约 20 分钟，新增费用 0。未用生图、未安装软件。

在 S3 目录依次运行：

```powershell
pwsh -NoProfile -File source/probe.ps1
python -B source/post.py
python -B source/study.py
python -B source/check.py
node ../../../skills/pixelcore/scripts/look.mjs plates/dojo-floor-test.png review/palette-test.png --ref ../../../../Assets/Art/Training/DuskDojo.png
```

前四步通过。最后是额外风格检查，预期 exit 1：地板版 15/16，唯一超标是保留原天空的总色数 12,988（原图 14,075）；限色试验 252 色、16/16，但天空色带明显。未声称通过完整 WebGL 工作流。检查脚本按文件结构解压并重组全部 21 帧，不等于 Aseprite 应用实开。未做 Unity 导入、实机与玩家验收。
