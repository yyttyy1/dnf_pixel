# F3 / 铜楔与铃声 · v01 · 2026-12-25

状态：原创像素预警、独立透明图集和离线合成样片，待主会话评审，无 Unity 改动。任务提示取 `docs/美术并行排期与提示词-v1.md` F3：五招按实际范围计时，裂盾可破、整盾抗破，飞石与尘、墙、钟分开；不改动作或规则。美术方向：深紫轮廓锁定危险边缘，铜楔沿轨道滚动；石靶内收，砸地齿向内迫近，敲铃后冷白回响取代暖色预警。

[1:1 叠图](review/contacts.png) · [范围标尺](review/range.png) · [无颜色与合并通道](review/shapes.png) · [原速](review/native.apng) · [3 倍慢放](review/slow.apng) · [邻帧](review/onion.png) · [旧门敲铃](review/bell.png) · [哨塔侧路](review/sentry.png)。动画按左上至右下依次为巡山、抛石、守门、砸击、撞墙、砸击中途敲铃；右下左上角为钟身缩略。六格同起，截取前 1600 ms，25 ms 采样；不展示完整硬直或收招。剑士仅静态脚底标尺，站在避开后的测试位，非操作录像。预警结束时以规则状态为准，视频不能代表 1 ms 判定。

## 五招的规则依据

左上原点，像素向右、向下为正，1194×672，32 PPU。见 `Config/{Enemy,EnemyAttack}.csv`、`Combat/{EnemyBrain,CombatActor,BattleSimulation}.cs` 和 `Adventure/CombatSliceView.cs`。下表为右向、无墙截断，三段数字依次为预警 / 生效 / 恢复的名义毫秒。端点判定含等号；Alpha 取像素中心，图形没有额外扩大半像素。

| 事件 | 毫秒 | 危险区（脚底相对坐标） | 预警标识 |
| --- | --- | --- | --- |
| watcher_charge | 900 / 500 / 1100 | X −24…284，Y ±38，路程 260 | 单楔、裂盾 |
| thrower_stone | 750 / 1 / 350 | 锁玩家 Target，矩形 X ±53、Y ±40 | 四角靶，裂盾，内圈仅倒计时 |
| gate_charge | 820 / 500 / 950 | X −38…318，Y ±41，路程 280 | 双楔、裂盾 |
| gate_slam | 520 / 130 / 880 | 锁首领 Target，(dx/87)² + (dy/47)² ≤ 1 | 齿圈、整盾 |
| gate_wall_charge | 720 / 500 / 720 | P2，X −38…348，Y ±43，路程 310 | 三楔、裂盾，够墙才亮墙标 |

- `BeginWarning` 冻结 `ChargeDirection`、`ChargeAxisY` 和 `TargetX/Y`。扫掠条是冲锋各步判定的并集，非同时全屏伤害。每步从旧 X 到新 X 左右加敌半径，深度为 `RangeDepth/2 + 12`，至多一次。现有 View 用 0.19 单位细线，不含半径或墙截短；`RangeX` 不能用作冲锋行程。石头与砸击虽然 CSV 同为 circle，实际 `ResolveArea` 分别为矩形和椭圆，均只在 `Attacking` 首个有效更新尝试一次。现有 Area 的 248×88 比例贴图无法表达两种实际边界。
- 近墙处理：中心可走距离 `d = min(travel, dir>0 ? 1126−radius−X : X−68−radius)`，先删 `travel−d` 像素，保留图集右端 16 px 线帽及 6 px 透明边，再按方向翻转；不缩放箭头。`review.py:fx` 演示。仅 `gate_wall_charge` 且预计可达墙时叠 `wall_target`。首领中心抵达 X=106/1088，墙标和撞击特效在 X=68/1126。撞晕以 `WallStunned` 为准，立刻终止冲锋并硬直 1400 ms，非 720 ms 正常恢复。示例 X=354 向左，走 248 px 用 400 ms。
- `IsWarning && CurrentAttack != null` 读取 `WarningProgress` 选帧；120 Hz 可量化时间，顿帧、暂停、打断、切相、死亡、重试及转房均跟随快照，结束立即撤地标和盾。破势图标只显示于预警，绑定 `IsInterruptible`；首领生效期不可破势，普通怪实际中断另按 `ResolvePlayerHit`。图标不承诺射程、MP 或冷却。`EnemyBrain.Update` 的 `onWarning` 目前未调用，不可单靠事件创建预警。`AttackSequence` 仅初始 0，未见递增，当前两阶段正常选择分别是普通冲撞和撞墙，砸击仅离线构造；待主会话处理。

## 接口与复现

- `atlas/` 下 13 张 RGBA PNG 共 143 格有效图（含 2 张静态图）。[manifest.json](manifest.json) 给左上分格、单格锚、名义毫秒和帧表。空格不播；静态 `ms:null` 随状态。Unity 对应 pivot=(ox/w,1−oy/h)，Point、无压缩，镜像用 w−ox。地标在人物下；墙闪、尘、飞石在人前，裂盾/整盾中心高度分别参照 `review.py:test_frame` 给出的 134/149/175/232/183 px（表中五招顺序），须避开旧标签。
- `E2/props/stone_00..07.png` 是石头本体，中心 (14,14)，由 E2 包提供，F3 只出尾迹与尘。450 ms 离手，S=(X+37×Facing,Y−73)，D=(TargetX,TargetY−10)，u=clamp((StateMs−450)/300)，P=lerp(S,D,u)−(0,280u(1−u))。尾迹 `stone_flight` 和转石按 u 取样，u=1 以 00 触地。若取消立即撤石。只在确认结算后播 `stone_dust` 300 ms，锁 `Target`；保留目标快照，因为 `CurrentAttack` 可能已清空。不要把 `EnemyAttack` 等同于已经命中。`wall_crash` 400 ms，图内已相对墙脚抬 52 px。
- `AdventureSession.UseBell` + `BattleSimulation.RingBell`：钟路首领房且 `BellAvailable`，仅 Warning 或 Attacking 可敲，**可中止整盾砸击**。`Interrupted` 且来源 `world.bell` 成功才播 `bell_source`（S2 铜铃 597,202）、`bell_break`（事件首领脚下），各 600 ms、硬直 1800 ms。不可重复、不可回滚已结算伤害。其他打断不播钟波。
- 重做：在根依次运行 `node .agents/art/production-v1/F3/export.mjs`、`python -B .agents/art/production-v1/F3/review.py`。本地 Node + pixelfx（MIT，只读 engine，保留原许可）和 Python/Pillow，无新增费用或安装；约 22 分钟。脚本、图案、像素和轨迹为本项目原创，参考 pixelfx 重落与冲击的节奏，不复用配方或外部游戏素材。预览另合成项目 IdleV2、E1–3、S1–2，标尺文字用系统微软雅黑，字体不分发。H7 标尺与色板、配置、源码和实际合成输入 SHA-256 见 [audit.json](audit.json)。
- 本包绕开固定写入技能目录的 CLI，用 pixelfx 内核直接导出并检查重复渲染、透明边及收尾；输出 13 图集，末次分项绘制中位数 0.011–1.556 ms，非 Unity 性能。60 帧危险区像素逐个匹配，三种冲锋共 576 次双墙截短边界校验通过。查看过两路原寸图、灰度、红绿/蓝绿通道合并和邻帧；后两种仅为去色压力检查，不代表医学模拟或玩家验收。仍待实机核验 HUD、镜像、多敌、顿帧及换相。
