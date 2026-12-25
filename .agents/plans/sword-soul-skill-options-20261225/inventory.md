# 剑士候选清单 · 供后续选 10 组

**30 个动作或架势样机 + 22 个支援条目，尚未选定 10 组。** [机器清单](catalog.json)的 `skills[]` 是唯一计数入口。全部为独立候选；名称供查对，动作和判定是本项目的原创试作，不能作为现役客户端技能树、正式动画、实机碰撞或上线结果。

## 参考范围和排除

按[国服多语种名称对照第 3 节](https://seicing.com/html/dnfclass/%E5%89%91%E9%AD%82.html)逐行核对，50 条有等级，另有 5 条无等级。结合 [DFO 官方改版说明](https://www.dfoneople.com/news/updates/1682/SLAYER%28M%29-NEO%3A-AWAKENING/NEO%3A-BLADE-MASTER)核对 95、100 级差异。仅排除 50 级极·鬼剑术（暴风式）、85 级万剑归宗、100 级万剑极诣·开天斩；觉醒阶段的普通招式和被动保留。普通跳跃、全职业通用面板和其他职业专属技能不在该职业表范围。

- 47 条有参考等级：45 条不高于 90 级，另有 95 级无形斩与无形剑意，仅供跨版本比较。嗜魂之手按跨职注明，不假设已取得资格。条目等级不写入本作成长表。
- 另列 5 个无等级条目：剑魂轻甲精通、鬼门关、光速之剑、武器节制、斩钢式。仅供核对不同版本的规则；未据此启用耐久、反射或属性变化。
- 心剑＝极·神剑术（破空斩），与破空拔刀斩（大拔刀）、拔刀斩（小拔刀）分别计数。流星落、瞬斩、无形斩单列；流心起式是架势，里·鬼剑术是普攻替换，卡赞是领域，均未默认占槽。三段刃、空之连刃、十字斩等别名不另立 ID。

## 四个有效分包

| 批次 | 数量 | 读表入口 | 时序与边界 |
| --- | ---: | --- | --- |
| A 通用与跨职 | 15 | [动作表](batch-common/skills.csv) | [52 段](batch-common/timeline.json)，含空中、抓取失败、穿透与落地分支。 |
| B 剑术与流心 | 8 | [动作表](batch-flow-mid/candidates.csv) | [32 段](batch-flow-mid/timelines.csv)，小拔刀 249 ms，猛龙 260 / 410 ms，流心起式不判攻击。 |
| C 进阶 | 7 | [动作表](batch-high/candidates.csv) | [30 段](batch-high/motions.csv)，破军斩龙击、幻影剑舞、流星落、大拔刀、心剑、瞬斩、无形斩。 |
| D 支援 | 22 | [规则表](batch-passive/passive-map.csv) | [离线预演](batch-passive/README.md)，16 条基线、1 条超上限、5 条未标级；不伪造出招段。 |

按 `id` 去重；`ss_…` 是选稿关联键，`sourceId` 是各组样机使用的 `swordsman_…`。`file` 指向唯一分包表；该目录下 `rules/<sourceId>.json` 供 A/B/C 调用。`batch-flow`、`batch-passive-data`、`batch-passives` 和 C 的旧表均不参与汇总。旧 `flow_thrust / rising_dragon / vacuum_draw` 分别归并到 `flow_stab / breaker_rising / air_break_draw`，猛龙只归 B。

## 接入与验收

- 先验证已有技能链衔接、格挡和拔刀，再验证多段、停步、墙边截短和目标免疫，最后核对跨职、跨版本及无等级条目。这是验证顺序，未按强弱排序。
- 候选映射为 [Skill → SkillSegment → SkillEvent 与 Animation](../../../Config/README.md)。段长取帧数 × 帧时长 × `DurationScale`，事件时点取已过段长 + 本段时长 × `At`；固定 120 Hz、绝对顿帧和原项目消耗保持独立。防守、架势、位移、投射物和效果触发不自动产生第二份伤害。
- [SkillTimeline](../../../Assets/Scripts/Combat/SkillTimeline.cs)只执行启用的 `hitbox`；额外钩子不代表已能位移、抓取、播放音画或切换空中状态。每个动作段需独立角色姿势与挂点，位移取规则，剑光和音效分离；空挥不发命中反馈，暂停、失败重试不残留实体。M4 四选三、正式四招及个人键位均未替换。
- 角色姿势、命中区、对应动作资源与取消边界分别见 [A](batch-common/README.md)、[B](batch-flow-mid/README.md)、[C](batch-high/README.md) 和 [音画接口](sword-soul-skill-vfx-audio/README.md)。候选清单不含正式数值、存档变更或默认选择。选择 10 组与同时装配 10 个按键是不同决策。

离线核对：项目根目录运行 `python .agents/plans/sword-soul-skill-options-20261225/build_catalog.py --check`。脚本比对 55 个参考标识、排除表、别名、四个分包、支援依赖与 `catalog.json`；不联网、不写盘。参考表可按每项 `referenceRow`（表头后从 1 开始）复核。
