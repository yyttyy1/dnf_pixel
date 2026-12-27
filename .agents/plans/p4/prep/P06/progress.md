# P06 · 月痕深庭动作特效

2026-12-26 上海，`D:/dnf`，master @ `0ae590c`。**13 段原创特效，110 帧已交 P07，未接入正式工程。** [动作与左右朝向](poses.png) · [落笔、截笔、回刻及开核对照](settlement.png) · [图集](Assets/Resources/P4/chapterfx/court.png) · [播放表](Assets/Resources/P4/chapterfx/court.json) · [源画](Art/court.js)。只写 P06 和 `.agents/tmp/p4-prep-p06/`；无 Unity/Player、逻辑变更、正式存档或 Git 提交。P07 负责独立联编和副本接线。

## 取用

源包 `Assets/Resources/P4/chapterfx/court.png`、`court.json` 各带 `.meta`。以 [P07 的 prepare.py](../P07/prepare.py) 合并，由其把表改名 `court-clips.json`，避免同键；运行资源键 `P4/chapterfx/court`、`P4/chapterfx/court-clips`。只采用 P07 的最终 `overlay/Assets`，勿再次拷入源表、预览和脚本。

RGBA 1936×1920，Point/Clamp，32 PPU，原寸 NPOT，关闭 mip 和压缩。左上起 0 基逐行，11 列 × 10 行，每格 176×192。`i=start+floor(ageMs*fps/1000)`，单次播放，`i>=start+count` 清除；Unity 矩形 `(i%11*176,1920-(i/11+1)*192,176,192)` 为整除，归一化 pivot 为 `(pivotX/176,1-pivotY/192)`。按战斗时钟采样；同房重试、切房、死亡等由桥清理。

`source`：跟所属怪物脚底，**特效原图朝右，Facing < 0 翻转**。`beast4` 本体原图朝左，Facing > 0 才翻，脚点 `(w/2,h-12)`。`point`：锁事件 X/Y，方向不翻、不追玩家。统一放在排序 1，角色下、预警填充 2、弧区 3、镜墙 4、判定 1949 和 HUD 下。J13 负责地面范围、亮口、幻影、盾面、碎镜、可破势、倒计时、回刻成败及锁核提示。

## 资源与事件

下表帧区间含首末。`EnemyWarning` 从预警开始每 125 ms 一帧，切换攻击、打断时即时关闭，末帧仅占预警余时。其余每 50 ms 一帧、共 400 ms；招式 active 只有 75 ms，余辉不改变判定。

| 帧 | 片段 ID | 事件 / Detail | 锚点 (px) | 动作与时序 |
|---|---|---|---|---|
| 0–6 | court_glint_windup | EnemyWarning / court_glint | source 56,157 | 月镜影，830 ms 镜沿月弧 |
| 7–16 | court_script_windup | EnemyWarning / court_script | source 46,152 | 复写吏，1200 ms 两次抬笔 |
| 17–25 | court_arc_windup | EnemyWarning / court_arc | source 23,191 | 守晷人，1050 ms 晷针扬起 |
| 26–36 | court_drain_windup | EnemyWarning / court_drain | source 47,191 | 1350 ms 沙漏聚砂 |
| 37–45 | court_seal_windup | EnemyWarning / court_seal | source 96,160 | 1050 ms 两侧紫色针光 |
| 46–53 | court_glint | EnemyAttack / court_glint | point 88,138 | 映月裂开，落到原锁点 |
| 54–61 | court_script | EnemyAttack / court_script | source 32,157 | 双列朱批落笔，避开墙口 |
| 62–69 | court_cut | Interrupted / court_script | source 32,157 | 截笔，取 TargetId 的复写吏；不放落笔 |
| 70–77 | court_arc | EnemyAttack / court_arc | source 3,182 | 分昼弧，面前铜金长弧 |
| 78–85 | court_drain | EnemyAttack / court_drain | point 88,156 | 漏刻汲能，紫砂上收；非实扣蓝提示 |
| 86–93 | court_seal | EnemyAttack / court_seal | source 88,153 | 封时镜，侧翼针光落下，非旧圈结算 |
| 94–101 | court_echo | EnemyAttack / court_echo | point 88,154 | 旧圈锁点，金色逆走刻齿，所有结果相同 |
| 102–109 | court_core | CourtCoreOpen / 空串 | source 88,186 | 真实开核上升沿，守晷人两侧青裂光一次 |

二相封时镜落墙后才发 `EnemyWarning court_echo`，已有提示，P06 不再绘制；再过 1200 ms 才有 `EnemyAttack court_echo`。踩盘等待、提前离盘、只撤离、正挡或被击都不能用作开核依据。唯有本次结算 `Reversed` 才会拉回守晷人并开核 2650 ms；`Interrupted court_echo` 不再叠放一遍。其他真实开核（如中断汲能、弹反/绕背断针、轮转收势）同样只依 `CourtCoreOpen`。二相换段硬直本身不作开核。

## 复验

只读 `.agents/tmp/p4-j16/Project/`，上级 `built-input.sha256` 摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`；对照 45 个相关输入均一致。制作只用项目本体、背景和私有 pixelfx 内核，参考内核示例的节奏，独立写画法。首轮看全帧，次轮修笔触绘制开销、透明边，第三轮用 `beast4` 试摆修武器轨迹和紫针遮挡，末轮收回映月及回刻的底边。没有导入示例角色、贴图或第三方原作素材。

在根目录执行，需 Node、Python、Pillow，试摆使用本机微软雅黑字体。`python -B .agents/plans/p4/prep/P06/Art/build.py` 在独占临时副本渲染、检查并重建 4 个文件。`python -B .agents/plans/p4/prep/P06/Art/preview.py` 复建两张试摆图；结算图还需 J13 既有 `.agents/tmp/p4-j13/run-ee3bb565/` 的 TSV 与 RGBA 采样；复跑 J13 后也可将对应 `run-...` 目录名作为参数。试摆用 J16 实际底图、角色帧，J13 13 份对应资产逐字节一致。`settlement.png` 为采样场景层、HUD 文案节选与新特效的离线合成；V 是 J13 夹具键。未模拟通用预警、全部技能层、阴影、闪白和完整 UI，非实机截图。近身重叠优先让人物挡住光效，真人连招、极端屏边及两个职业实机观感留后续体验。

`pixelfx check`: 1 pass，0 fail，0 warnings；删去唯一末尾空帧。110 帧非空，每格四边透明留白 ≥2 px，事件/招式、索引、帧率、锚点和预警时长检查通过。按 1194×672 的 `Back=424 / Front=582` 扫全帧有效像素 y∈[237,590)，换算 1280×720 HUD 位于 [253.93,632.15)，避开 198 结束的提示和 634 起的技能栏。两个 GUID 在 J16 `Assets` 无冲突。实际联编与播放器验证以 P07 的最终实图复验为准。

```text
e68a413201bb95e4c70ce830525533bb8743e7fd359c4be85a0677edc17314a8 court.png
a72b51c3c300cfbfe12a2a54ca6b5a6d97f626550d7a93ada9784169d57a7ecd court.json
81789af872bd737fed7a6a615df776c5d7d5b8ff83110e8be36e41e2a9c2a54d court.png.meta
12fdf16ceaa21be29f02e90e04d037bb36e5167ef43a4a8357666d975433cc6d court.json.meta
```

token 用量或压缩阈值不可读取，无法精确判断 90%。以此独占包交接，勿跨写共享记录。
