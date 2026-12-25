# U2.1 · 暮铃道场与山道战斗 HUD

2026-12-25 上海。只读候选，待主会话和用户看图。**未接 Unity**，以下为离线合成，手摆状态不代表一条实机录像或同一角色档案。先看 [彩色与灰度索引](checks/index.png)、[近身 / 间场对照](checks/dojo-before-after.png)、[原件 4×](checks/parts.png)。

| 核对点 | 1280×720 原尺寸样图 |
|---|---|
| 训练三心、用时、命中、三波、伤害字、机关与重练 | [一波命中](preview/dojo-hit.png)、[间场](preview/dojo-clear.png)、[二波近桩](preview/dojo-near.png)、[三波前沿](preview/dojo-wave3.png)、[失败](preview/dojo-loss.png)、[胜利](preview/dojo-win.png) |
| 巡山偶、抛石偶、两处伤害、四招读秒、缺蓝锁、追击、改键 | [空蓝](preview/empty-mp.png)、[人影重叠](preview/overlap.png)、[低血 + 长键 + 前沿双落点](preview/front-edge.png) |
| 守门人、强化破势、旧门铃、哨塔侧路 | [一阶段 / 精准格挡](preview/boss-p1.png)、[二阶段 / 低血](preview/boss-p2.png)、[耗铃 / 基础格挡](preview/bell-used.png)、[整盾](preview/sentry-armor.png) |
| 重练与结算 | M1 [失败](preview/m1-loss.png)、[三房通过](preview/m1-win.png)；M2 [门槛](preview/gate.png)、[奖励受阻](preview/blocked.png)、[三层通过](preview/m2-win.png)；M3 [长键重试](preview/retry.png)、[路线胜利](preview/victory.png) |

## 主会话取用

只取 [png/](png/) 12 张原倍 RGBA 无字件；另读 [U1.1](../U1/CONTRACT.md)、[I2](../I2/icons.json)。[layout.json](layout.json) 按图名列出组件 `[id,x,y,w,h,…]`、文本容器 `area`、墨迹 `ink`、世界标记 `worldTags` 和独立 `dialog`。左上原点；边界右下不含。组件和文字为 1280×720 设计坐标，世界标记为 1194×672。旧 HUD 直贴会错位，先按 `FitCamera` 投影再在独立界面层绘制。1280 窗世界缩放 `15/14`，最近邻画成 1279×720，剩余 1 列；实际接入用投影，不要强制裁一列。设计视图缩放取窗口两轴较小值，等比居中。

- 头像取工程 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png` 的 `[34,7,93,66)`，最近邻 38² 加 1 px 外圈成 `portrait` 40²；`portrait-rim` 48²，`slot` 32²，中心各留 40²、24² 透明。图件一律 2×、Point、无 mipmap，键帽和数字另绘。`heart` / `heart-lost` 道场专用，`vital-lock` 是生命告警菱形，非禁用锁。
- `track` 11×10 左右各留 5 列，只拉中列；显示高 20，内部四边缩 4。`hp / critical / mp / boss-band` 原图都是 3×6，水平裁填至比值，零值不画，正值至少 2 设计单位。`phase-notch` 7×11 对齐半血刻度。读 `MaxHp/MaxMp` 和敌 `MaxHealth`，不写死 M1 的 100。≤20% 为本稿视觉告警，不新增规则。
- 键名从 `InputActionId` + `InputRouter.KeyLabel` 取；键帽高 32、宽 `max(36,字宽+20)` 进偶数。上下两行各 384 宽，四招从左到右 `BasicAttack / Chase / Break / Guard`，I2 24² 图放入 32² 槽。读 `*CooldownMs`，遮片自下向上按剩余 /（配置冷却 × `CooldownScale`）裁，另绘秒数，正值向上至十分位，避免显示 0.0 仍不能用。返冷、退款随值更新。普攻回蓝基础 8，带装须计 `basicHitMpBonus` 和满足阈值的 `basicHitHighHpBonus`；格挡按 `PerfectGuardActive / GuardActive`，蓝量不足 25 的破势标锁和所需 MP。
- `EmpoweredBreakReady` 控制“强化破势”，长键时保留文字、收掉重复图标。追击高亮依赖 [战斗组隔离补丁](../../../plans/m4/combat-input/combat-input.base.patch) `BattleSimulation.CanChase`，可接才亮。正式基线只有私有 `chaseWindowMs`，且 `StartChase` 未先验足额 MP，勿仅按普攻动作或蓝量猜。普攻命中开 450 ms，追斩标费 20，样张未将空蓝表现为单独锁住追斩。
- 首领只在存活时显总条，阶段读 `Phase`；警告与裂盾、整盾读 `IsWarning / CurrentAttack / IsInterruptible`。砸击为离线构造覆盖，不宣称现 AI 必走。敲铃只在 `WorldBoss && BellAvailable` 的旧门路线、预警或攻击时提示可打断；成功才换已用，重试重读会话。保留场景本身的绳结、墙标和地面范围。动作、格挡和受击图中的剑士都只是静态站姿标尺。
- 训练 `Reset()` 回第一波，M1 失败重试当前房、已通关重开三房。M2/M3 失败只重练当前房，保留养成；`Completed` 不提供 `RetryRoom`（会话返回 false）。`RewardBlocked` 优先给 `RetryReward`，与 M2 旧版共址的重练分开。只有路线保存成功才使用“已保存”版，不能吞掉 `LastMessage` 中路线待重试或写盘失败。具体首通、经验装备掉落看 U3，暂停 / 改键看 U5。战斗演示省略长会话通知和完整构筑明细，接入时单独处理，勿叠在锁线区。

## 避让与实测

[复核数值及读取文件 SHA-256](checks/audit.json)：20 张、514 段本机微软雅黑文本，分别在常驻 HUD 与弹窗内测墨迹，未越文字宽度或互相重叠。常驻 HUD 包括血条、飘字与盾，逐张和角色、脚影、地面预警 Alpha 相交均 0 px；结算时的全屏遮罩、面板不算战斗遮挡。未检验任意体型、改键组合、跳跃轨迹、实机字体或动态抖动。

1. `S3/trace.json` 的 tick 91 取受击，566 取二波近身 `(366,445)` / 桩 `(398,446)`，旧血条矩形 `[360,341,436,351)` 与人影重叠 217 源像素。本稿血条与伤害组上移 22 至 y319 后为 0。tick 312、419 均 `Intermission`，`FlashMs=139.99988`，旧 `>0` 仍保留末击 12；建议 `Fighting && FlashMs>0` 才显示飘字，不改冻结逻辑。训练用时为 tick/120 的示意，实机取 `ElapsedMs`。三波前沿为手摆压力图。
2. 标记按脚点由远及近试放，先按体高抬起，再以 22 px 为第一挡避开人物、预警和已占用区，必要时横移带小箭头。双抛石偶第二组平移 `(72,-22)`，均保留末击字。训练飘字以 `y−159+FlashMs/13` 为中心，战斗 320 ms 伤害数据由敌人读取。接入时建议锁一次分道到该次受击结束，无法安放时先撤次要飘字。避让只移动标记，不移动角色、靶或判定。
3. `F3/manifest.json` 五招各取全部 12 帧，敌脚点按最前 564、锁定玩家的飞石按 582。投影后到 y672 底栏净距依次为巡山 27、抛石 6、守门 24、砸击 17、撞墙 22 设计像素。第三波右桩预警至设计 y643，距 y648 下栏 5。底栏为贴边辅助条，文字仍在安全区内。面板、头像、技能、数值与地面特效未烘进同一张运行图。

## 制作与复现

按 `docs/美术并行排期与提示词-v1.md` U2，提示摘要：铃庭铜扣，先保脚点和预警，试排空蓝、低血、重影、追击、强化、两相与失败胜利。美术细节见 [DECISIONS.md](DECISIONS.md)。只读项目 U1.1、I2、S1–S3 与 E1–E3 / F3 当前稿，`Assets/Scripts/{Training,Adventure,Combat,Progression,Input}` 与 `Config`。本包原创像素阵列和母版头像裁图；项目内输入来源、使用边界沿用上游 README；本机系统 Microsoft YaHei 常规 / 粗体只渲染检查图，不分发字体文件。无外部图、安装、生图调用或新增支出。

工程根运行 `python -B .agents/art/production-v1/U2/source/check.py` 重建本包图件和报告；本机 Python 3.13、Pillow 13，上海 13:41–14:05 约 24 分钟。可改 [像素与裁图](source/parts.py)、[场景投影](source/stage.py)、[排版](source/hud.py)、[样例和检查](source/check.py)。输出仅静态界面与状态图，未改正式 HUD、未运行 Unity、未验证键鼠操作、动画过渡、窄窗或真人观感。
