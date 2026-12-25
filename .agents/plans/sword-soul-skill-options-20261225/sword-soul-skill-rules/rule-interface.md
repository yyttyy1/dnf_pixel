# 剑魂非觉醒技能组规则接口草案

本目录只定义候选技能组的机器可读接口和检查器，不包含具体技能候选，也不改 `Config/Skill*.csv`。

## 与现有四表的映射

| 候选字段 | 正式表字段 | 规则 |
| --- | --- | --- |
| `skillId` | `Skill.Id` / `SkillSegment.SkillId` / `SkillEvent.SkillId` | 小写下划线，候选内唯一；正式接入前才决定最终 ID |
| `name` / `kind` | `Skill.Name` / `Skill.Kind` | `active`、`buff`、`summon` 等按真实技能归类；被动没有时间轴时仍需说明 |
| `cooldownSeconds` / `mpCost` / `charges` | `Skill.Cooldown` / `Mp` / `Charges` | 候选阶段可以是占位值，但必须标记 `placeholder=true`，不能写回正式表 |
| `target` / `facing` / `moveAllowed` / `interruptible` / `guard` | 同名 `Skill` 字段 | 只描述接口语义；不在候选阶段改变旧招规则 |
| `segments[]` | `SkillSegment` | `index` 从 1 连续递增；最后一段 `chain=end`，其余为 `next`；`durationScale>0` |
| `events[]` | `SkillEvent` | 事件必须引用已有段；`at` 在 0..1；命中事件才填写形状、尺寸、伤害和顿帧 |
| `resourceHook` | 规则核心接口 | 只允许 `on_start_success`、`on_hit`、`on_perfect_block`、`none` 等已说明的事件语义，不能直接写存档 |

## 时间轴与事件约束

- 时间轴由段动画自然时长乘 `durationScale` 得出；事件时点为前置段总长加当前段时长乘 `At`。
- 施放成功后才起算冷却和消耗 MP；失败起手不扣资源、不启动冷却。
- 事件在 120 Hz tick 里按跨过边界触发；同一时刻多个命中事件取最长 `HitstopMs`。
- `hitbox` 必须是 `rect` 或 `circle`，尺寸为正，向前偏移为正，`OffsetY` 向上为负；`Damage` 可为占位值但须标记。
- `vfx`、`sfx`、`lunge`、`invuln`、`projectile` 只携带 `Ref` 和必要参数，不能把剑光、剑气或残影烘进角色动画帧。
- 每个候选可以独立禁用；禁用时不得影响普攻、追斩、破势、回风守、房间回放或其他候选。

## 资源与失败路径

- `TryStart` 检查前置、地面/受击状态、MP、冷却和技能装配；成功后才写入时间轴。
- `on_start_success` 负责一次性消耗和冷却开始；命中事件不重复扣款。
- `on_hit` 只产生命中/受击/回蓝等事件，实际效果由规则核心按事件类型处理。
- 暂停、设置、换房、失败重试和新档重开不得遗留候选的资格、冷却、事件或短按缓存。
- 试作稿中的资源和冷却只能来自候选说明，不能自动覆盖既有正式技能值。

## 候选文件最低字段

每个技能组的 JSON 至少包含：`skillId`、`name`、`awakeningExcluded`、`placeholder`、`kind`、`target`、`facing`、`segments`、`events`、`resourceHook`、`sources`、`limitations`。`awakeningExcluded` 必须为 `true` 才能进入本阶段的非觉醒候选池；三个觉醒大技能组不提交候选文件。

具体技能盘点、动作节奏和特效/音效由其他分包填入；本包只提供接口和检查器。
