# H7 v01 · 315 ms 横斩过身 / 单帧试清稿（待用户确认）

2026-12-25，工程 `D:/dnf`。只试 H3 v04 的 315 ms，命中 249 ms 后继续转腰。面向屏幕右边，解剖右手在护手旁，左手在柄尾旁；右脚提跟、左脚承重，仍是小步。无刀光、背景或移动位移。没有补帧、做回放、写 Assets 或进行 Unity 验收。

先看 [同机位对照](review/compare.png)、[原尺寸检查](review/native.png)、[五件试合](review/assembly.png) 与 [握柄等局部](review/edges.png)。[单帧原稿](pixel/315.png) 全画布，无标注、无底色；[放大](review/clean-8x.png) 仅便于检查。R1、R2 和 face-check、actual 是过程检查图，不用于合成。

## 来源与画法

- 项目内只读：`../horizontal-draw-v2/model/v03/{calibration.json,model-prompt.md}`，`../horizontal-draw-v2/action/v04/{pose.py,rig-check.json,visibility.json,frames/{main,id,clay}/315.png}`。`render/` 的白模、底稿、分件 ID 仅用于对照。`silhouette.png` 和 `visible-id.png` 是本帧手绘后的剪影和可见部件归属。
- 以 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png`、`../basic-v1/identity/{head,face-base,expression}.png`、`../H1/{palette.csv,measurements.json}` 校准短白发、银扣、蓝眼、蓝灰米白服、皮肤与鞋型。H3 315 ms 和 H4 440 ms 走路通过复用预检由主会话确认；没有重跑走路。
- 制作提示：保持 57×55 头框；随视角收眉、露耳，近侧手臂跨过背心；一格缠柄露在两拳之间；宽刃翻平，保留投影缩短；靴底分近远。`source/art.py` 每个字母或数字是一格，`.` 不落笔；手排轮廓、阴影与像素簇。姿态参考不参与上色，只有原项目待机色样用于读色。无外部图源、在线生图或额外付费。Python 3.13.2 / Pillow 13.0.0；预览文字使用本机微软雅黑，未打包字体。
- 约 24 分钟至出图（上海时间 13:10 建 H7，13:26 首版全身，13:29 第二版，13:34 完整检查板）；两轮修边：鬓发避耳，眼睛回收、眼神转向；补蓝柄、压腰扣、收窄靴头并分开两手。一次性建模沿用上游，不计入单帧耗时。

## 接口与验证

`pixel/{Head,Expression,UpperBody,LowerBody,Weapon}.png` 是完整五件，`pixel/masks/` 同名文件为白色可见蒙版，取其 Alpha。二者均为 256×192 真透明 RGBA 0/255，禁止裁满或自动居中。复合时各件完整图乘对应蒙版后叠加。腰带和手指是各自原槽的前景片，剑在手掌前、手指后，不能固定整层先后；改变衣物或武器形状需重新出蒙版。

- [尺度](scale.json) 与 [锚点](poses/anchors.json)：32 PPU，左上为原点，底中 `(128,192)`，Idle 对位 `(+64,+64)`，不重复烘焙根位移。右/左前掌下边界 `(125,180)`、`(150,179)`，近脚底为 y=179 像素，远脚底为 y=178 像素。主/副握 `(148,135)`、`(143,135)`；护手 `(152,135)`，尖 `(193,135)`。投影来自 v04 回读，脸、颈、腰为绘画定位估计。
- [色板](palette.csv) / [预览](review/palette.png)：色键均有母版取样坐标；H1 未列出的过渡色直接查同一 IdleV2。色板含备选过渡色，本帧可见 51 色。
- [离线检查数据](checks.json)：整帧包围盒 `[108,67,194,180)`，4008 个实色像素。五件载入后按可见蒙版反序试合，差异 0 像素，无内孔。7 个投影标记最大偏差 0.4662 px。两握偏差分别 0.3923、0.0722 px，手指压住 53 个武器像素；完整武器 y=135 从 139 至 193 无断点。已看原尺寸深浅底、剪影、放大图和蒙版试合。未验证新换装、实机、连续动作或发布许可。

在工程根目录只读核验：`python -B .agents/art/swordsman/2026-12-25/H7/source/check.py`。如负责人需要在副本重出图，执行 `python -B .agents/art/swordsman/2026-12-25/H7/source/build.py`；会覆盖副本同名交付，不生成其他帧。上游和 H7 此版供其他包只读。
