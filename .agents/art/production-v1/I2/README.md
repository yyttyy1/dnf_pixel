# I2 v01 · 暮铃镇剑士图例

2026-12-25，待审，未接 Unity。[总览](checks/legend.png) · [原尺寸](checks/native.png) · [灰度](checks/gray.png) · [四态](checks/states.png) · [三路长文案](checks/route-text.png) · [亮底](checks/light-4x.png) · [暗底](checks/pixels-4x.png)。

交付 `png/` 19 张独立 RGBA：4 技能 24²；3 资源、4 战斗状态、5 规则效果、3 路线 16²。按 [U1.1](../U1/CONTRACT.md) ×2 最近邻显示，一圈透明像素，居中；不裁边、不压缩、不开 mip。数值、按键、中文、焦点框、禁用锁、倒计时、冷却遮罩均独立。图例表与四态图只供核验，不是整页菜单。运行时请使用 [icons.json](icons.json) 的键查找对应 `file`。不要扫描检查图或源稿当作资源。

## 触发与解除

下表左列为文件名（省略 `.png`）。四招对应 `Config/Skill.csv`、`InputActionCatalog` 和 `CombatSliceHud` 的顺序；用绑定查询键名。冷却采用 `BattleSimulation` 对应 `*CooldownMs`，M1 超过 1 ms 才显示数字。动作结束关闭施放态，冷却归零关闭倒计时；进房时读实际值，重试会重置冷却。跳跃是动作，不占第五个技能槽。

| ID | 启动 / 展示 | 解除 / 切换 |
|---|---|---|
| swordsman_basic_attack | BasicAttack / combat.basic；普攻启动 | 命中回蓝并开启追击窗口；转追斩或动作结束撤高亮 |
| swordsman_chase | Chase / combat.chase；普攻命中后的窗口内成功启动 | 启动即清窗口，命中可返冷却；普通消耗标称 20 MP |
| swordsman_break | Break / combat.break；MP ≥25 且启动成功 | 启动即消耗强化；被霸体拒绝且未成功打断时在收招后退 25 MP 并清本招冷却，强化不退 |
| swordsman_guard | Guard / combat.guard；回风守启动 | 下一行两个小盾按段切换，100 ms 收招段无格挡 |
| perfect_guard → guard | GuardActive 时先判 PerfectGuardActive，精准 150 ms → 基础 160 ms | 离开对应段撤下；仅正面实际挡住才回 25 / 10 MP，窗口本身不代表成功 |
| jump | IsJumping 为真 | 落地或状态清理；暂停、设置和重试清空 |
| warning | 当前存在 IsWarning 的敌人，M1 列首条预警 | 退出预警时重查，其余无预警则撤下；不替代地表落点 |
| hp / mp | 生命、蓝量动态绘制当前值与上限，M2/M3 用 `MaxHp` / `MaxMp` | 数值变化刷新，归零留图；离开相应栏位隐藏 |
| experience | `profile.experience` 与 `LevelData.expToNext`，城镇 / 角色页 / 经验掉落 | 读档与结算后刷新，关闭面板或离开对应栏位隐藏 |
| mountain_trial | 山道双峰；standard，满足 CanEnterLayer 且列在 AvailableRoutes 时显示 | 离开路牌或当前条件不满足则撤下 |
| sentry_route | 拱桥；修复 bridge 后有 world.choice.bridge，boss_direct | 与钟互斥；关面板收起，不因战斗结算删路 |
| bell_gate | 悬铃；修复 clock 后有 world.choice.clock，boss_bell | 与桥互斥；关面板收起。战斗中复用此图表示铜铃可用，具体见下 |

修复确认可以预览相应图例；路牌按 `WorldService.AvailableRoutes()` 筛选，只显示可入路线。钟楼战内 `WorldBoss && BellAvailable` 出提示；玩家使用 `Interact`，守门人正在预警或攻击且成功被打断才消耗。失败仍可用；重试由 `AdventureSession.RetryRoom()` 按路线及已领取记录重算，不新建消耗品。材料和装备使用 I1 原图，传送点沿用路线标识，勿将隐藏事件状态预先展示。

## 七条效果共五图

[modifiers.csv](modifiers.csv) 列出七个规则 ID、装备 ID、触发、条件、数值、上限与解除。图标对应现有装备说明与构筑值。以下为规则时序，不表示已有额外 HUD 动画。

- `restore_mp`：`basic_mp_4`（巡林人短刃，+4，限 8）和 `basic_high_hp_6`（回响佩饰，+6，限 12）。按命中事件一次结算，基础 +8；`HpAbove:70` 在现代码是 ≥70%，两项均满足时总计 +18，不超 MaxMp。格挡回蓝仅复用语义，不触发这两条。
- `refund_cooldown`：`chase_refund_800`（暮铁长剑）命中时追斩剩余冷却减 800 ms，词条上限 1200 ms，最低归零。当次生效，与常驻缩短分开。
- `empower_break`：`perfect_break_75`（断门锋）与 `perfect_break_50`（守势徽记），装备总和封顶 +100%。精准挡成功且构筑该值大于零，`EmpoweredBreakReady` 才置真。重复成功不堆次数；下一次破势成功启动即消耗，落空也消耗。换房 / 重试清空。
- `damage_taken`、`cooldown_reduction`：逐风战靴同时带 `reckless_guard`（承伤 +20%，限 35%）、`reckless_cooldown`（冷却 −25%，限 40%，当前倍率 ×0.75）。切换到不含该靴的构筑后取消，入战读构筑快照。MaxHp −15 是基础属性，不是第八条效果。利弊并列，数值正负号外置。

## 待接入与复验

可追击只列需求：`chaseWindowMs` 由普攻命中设 450 有效 ms，启动、超时或重置清除。目前字段私有，`StartChase()` 没有足额 MP 检查。U2 能复用追斩图与焦点框，需规则层先公开可靠资格。`EmpoweredBreakReady` 有字段，现 HUD 仅显示装备说明，后续亮起提示时复用 `empower_break`。不另画未接入技能、锁定路线、传送交互、低血/空蓝状态或独立倒计时；动态数据与主界面状态归 U2–U4。

提示：按 `docs/美术并行排期与提示词-v1.md` I2，四招、现用资源、状态、路线，七条规则按义复用。输入版本 master `ffbfc53` 工作树 `Config/{Skill,SkillSegment,Animation,Item,Modifier,WorldRoute,WorldInteractable}.csv`、`Assets/Scripts/` 下 Adventure 三套 HUD、InputActionCatalog、BattleSimulation、SkillTimeline、CombatBuildFactory、AdventureSession、WorldService；U1.1 提供颜色和试排组件。`source/*.pix` 为原创逐像素字符源，每行代表一排，`.` 透明，左右留 2 px，外描 1 px，字母色号见 build.py。采用 pixelcore UI 静态图例方法，Python + Pillow 13.0，系统微软雅黑仅绘检查图、不分发字体。无外部图像、付费调用或新增安装，耗时约 19 分钟。

从本目录依次运行 `python -B source/build.py`、`python -B source/proof.py`（含逐项核验，读取相邻 U1 组件和 Windows 字体）。只复核原图与规则可运行 `python -B source/check.py`。读回结果见 [逐图边距和哈希](checks/report.json)，限制见 [progress.md](progress.md)。
