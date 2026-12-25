# 送选前缺口 · 2026-12-25 基线

**暂不送选。** 依据[版本计划 §9.4](../../../../docs/版本详细计划书-v1.md#94-剑魂全量非觉醒技能组候选)和[候选计划](../proposal.md)。本版已验证目录、分段计时、回调派发和独立浏览器展示；仍需证明候选的资源引用有对应实现、消耗接口明确、适用的规则分支可隔离回放。以下是三个补包交付前的快照，复核时以新包最终报告及其实际输入版本为准。

## 哪些数字可以相加

| 有效批次 · 来源 | 组 | 段 | 判定 | 位移 | 投射 | 音效 | 特效 | 事件合计 | 预检与限制 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [A](../batch-common/timeline.json) | 15 | 52 | 18 | 5 | 1 | 1 | 7 | 32 | [15 份规则](../batch-common/progress.md)，完整输入示例路径 |
| [B](../batch-flow-mid/timelines.csv) | 8 | 32 | 10 | 6 | 0 | 18 | 10 | 44 | [8 份规则](../batch-flow-mid/progress.md)，空挥、全中、末段取消 |
| [C](../batch-high/motions.csv) | 7 | 30 | 19 | 2 | 1 | 26 | 23 | 71 | [7 份规则](../batch-high/progress.md)，另有本批点木桩几何演练 |
| 合计 | 30 | 114 | 47 | 13 | 2 | 45 | 40 | 147 | 47 判定 + 100 旁路 |

[D 表](../batch-passive/passive-map.csv)另有 22 条支援：D01–16 有条件预演，D17 `ss_intangible_intent` 超 90 级，D18–22 未定级。后六项默认禁用，预览只显示条件。D 不纳入 30 条动作、耗蓝分组或 147 个事件。[清单](../inventory.md)以 `ss_…` 关联 `sourceId`，每组规则取 `file` 所在目录的 `rules/<sourceId>.json`。编号来自 [candidates.json](candidates.json)，**不可按原表行号拼接**，例如 C01 是破军斩龙击，C 批原说明的 C1 却是幻影剑舞。旧批次不累加。

静态核对：[目录](../catalog.json)的 52 项与三排除项、A/B/C 三份分段表、30 份规则、[角色动作](../motion-runtime/motion.json)、[计时](../skill-timeline-probe/report.json)、[事件桥](../event-bridge/report.json)、[页面报告](verification.json)一致。逐段核起点、段长、动画键与规则取消窗，按段号及事件序对照事件类型、引用和主动时刻（差异小于 0.001 ms）。[计时组](../skill-timeline-probe/progress.md)的 180 条轨迹和[事件桥](../event-bridge/progress.md)的 180 条完整回放、60 条生命周期回放各有独立用途。原时间轴只处理 `hitbox`，桥接成功只证明事件送达，尚未证明执行后果。

## 消耗与冷却：30 组，按技能数

`cost-adapter` 负责复核。状态来自 [计时检查器](../skill-timeline-probe/check.py)的 `resourceStatus`；`NO_HOOK` / `UNBOUND` 分的是 [规则接口](../sword-soul-skill-rules/rule-interface.md) `resourceHook`，**不描述声音、图片或特效缺失**。

| 编号（ID 见下表） | 原字段 | 待补证据 |
| --- | --- | --- |
| A01–15（15） | `none` → `NO_HOOK`，`mpCost=0`、`cooldownSeconds=0`、`charges=1`，均为占位 | 逐组声明不扣费、未定或演练注入的策略；0 不能当作已批准的免费或无冷却。 |
| B01、B02（2） | `none` → `NO_HOOK`；[说明](../batch-flow-mid/README.md)建议 0 MP，JSON 省略成本和冷却 | 保留普攻替换、架势的无消耗路径，分别说明冷却与重入；不能补成强制扣蓝。 |
| B03–08、C01–07（13） | `on_start_success` → `UNBOUND`；JSON 省略成本和冷却 | 只在起手成功时结算一次，明确未绑定时的处理。补前置失败、重复输入、多段不重扣、取消与重试的隔离证据。 |

17 组没有消耗钩子，13 组声明了起手成功钩子。原夹具借破势的 25 MP / 8 秒测拒绝、成功、取消、到期与重置，不能据此给任何候选分配数值。候选可用标明出处的占位或明确不适用，不要求冻结正式费用。

## 按 ID 核对 100 次旁路请求

每个位置写作 `段号.事件序`（从 1 开始），不是小数。相同引用列出全部位置。L 表示位移，P 表示投射，`—` 表示无此类显式请求，不推定丢失文件。判定列仅列 47 个 `hitbox` 的无顿帧设计时刻，未算入 100 次。下表由 [事件桥报告](../event-bridge/report.json) 与 [预览清单](candidates.json) 按 ID 对齐。

### A · NO_HOOK

| ID | hitbox (ms) | sfx | vfx | lunge / projectile |
| --- | --- | --- | --- | --- |
| A01 `ss_ghost_slash` | 272.4 | — | `dusk_crescent` 2.1 | — |
| A02 `ss_uppercut` | 164 | — | — | — |
| A03 `ss_block` | — | `steel_ready` 2.1 | — | — |
| A04 `ss_thrust` | 136.2 / 253.8 | — | — | — |
| A05 `ss_silver_airdrop` | 290.4 | — | `impact_ring` 2.1 | — |
| A06 `ss_air_combo` | 105 / 222.4 | — | — | — |
| A07 `ss_kazan_field` | — | — | `field_boundary` 2.1 | — |
| A08 `ss_wave_grab` | 154.1 | — | — | — |
| A09 `ss_crash_strike` | 303.2 | — | `stone_dust` 3.1 | L `forward_44` 1.1 |
| A10 `ss_triple_slash` | 104.4 / 272.8 / 455.5 | — | — | L `forward_38` 1.1<br>L `forward_34` 2.1<br>L `forward_40` 3.1 |
| A11 `ss_ground_wave` | — | — | — | P `wave_runner` 2.1 |
| A12 `ss_backstep_slash` | 166.2 | — | — | L `back_30` 1.1 |
| A13 `ss_cross_cut` | 157.2 / 273 | — | `cross_joint` 3.2 | — |
| A14 `ss_moon_slash` | 128 / 281.6 | — | `silver_arc` 3.1 | — |
| A15 `ss_soul_grip` | 142.9 | — | `grip_release` 3.1 | — |

### B · B01–B02 NO_HOOK / B03–B08 UNBOUND

| ID | hitbox (ms) | sfx | vfx | lunge / projectile |
| --- | --- | --- | --- | --- |
| B01 `ss_li_gui` | 178 / 260 / 398 | `blade.skill.windup.swordsman_li_gui` 1.1<br>`blade.skill.release.swordsman_li_gui` 2.1, 3.1, 4.1 | `blade.skill.release.swordsman_li_gui` 2.2, 3.2, 4.2 | — |
| B02 `ss_flow_stance` | — | `blade.skill.windup.swordsman_flow_stance` 1.1 | — | — |
| B03 `ss_flow_stab` | 165 | `blade.skill.windup.swordsman_flow_stab` 1.1<br>`blade.skill.release.swordsman_flow_stab` 2.2 | `blade.skill.release.swordsman_flow_stab` 2.3 | L `flow_stab_thrust` 2.1 |
| B04 `ss_flow_leap` | 244 | `blade.skill.windup.swordsman_flow_leap` 1.1<br>`blade.skill.release.swordsman_flow_leap` 2.2 | `blade.skill.release.swordsman_flow_leap` 2.3 | L `flow_leap_leap` 2.1 |
| B05 `ss_breaker_rising` | 200 | `blade.skill.windup.swordsman_breaker_rising` 1.2<br>`blade.skill.release.swordsman_breaker_rising` 2.1 | `blade.skill.release.swordsman_breaker_rising` 2.2 | L `breaker_rising_dash` 1.1 |
| B06 `ss_flow_rise` | 230 | `blade.skill.windup.swordsman_flow_rise` 1.1<br>`blade.skill.release.swordsman_flow_rise` 2.2 | `blade.skill.release.swordsman_flow_rise` 2.3 | L `flow_rise_rising_slash` 2.1 |
| B07 `ss_draw_slash` | 249 | `blade.skill.windup.swordsman_draw_slash` 1.1<br>`blade.skill.release.swordsman_draw_slash` 3.1 | `blade.skill.release.swordsman_draw_slash` 3.2 | — |
| B08 `ss_dragon_dash` | 260 / 410 | `blade.skill.windup.swordsman_dragon_dash` 1.1<br>`blade.skill.release.swordsman_dragon_dash` 2.2, 3.2 | `blade.skill.release.swordsman_dragon_dash` 2.3, 3.3 | L `dragon_dash_dash1` 2.1<br>L `dragon_dash_dash2` 3.1 |

### C · UNBOUND

| ID | hitbox (ms) | sfx | vfx | lunge / projectile |
| --- | --- | --- | --- | --- |
| C01 `ss_dragon_breaker` | 240 / 372 / 642 | `dragon_breaker_prepare` 1.1<br>`dragon_breaker_swing` 2.4, 3.3, 4.3 | `dragon_breaker_arc_2_60` 2.3<br>`dragon_breaker_arc_3_72` 3.2<br>`dragon_breaker_arc_4_162` 4.2 | L `rush_84` 2.1 |
| C02 `ss_phantom_sword_dance` | 240 / 360 / 480 / 600 / 720 / 880 | `phantom_sword_dance_prepare` 1.1<br>`phantom_sword_dance_swing` 2.3, 2.6, 2.9, 2.12, 2.15, 3.3 | `phantom_sword_dance_arc_2_60` 2.2<br>`phantom_sword_dance_arc_2_180` 2.5<br>`phantom_sword_dance_arc_2_300` 2.8<br>`phantom_sword_dance_arc_2_420` 2.11<br>`phantom_sword_dance_arc_2_540` 2.14<br>`phantom_sword_dance_arc_3_100` 3.2 | — |
| C03 `ss_meteor_fall` | 240 / 400 / 560 / 830 | `meteor_fall_prepare` 1.1<br>`meteor_fall_swing` 2.4, 2.7, 2.10, 3.3 | `rain_marks` 2.1<br>`meteor_fall_arc_2_80` 2.3<br>`meteor_fall_arc_2_240` 2.6<br>`meteor_fall_arc_2_400` 2.9<br>`meteor_fall_arc_3_190` 3.2 | — |
| C04 `ss_air_break_draw` | 829 | `air_break_draw_prepare` 1.1<br>`air_break_draw_swing` 4.4 | `air_break_draw_arc_4_129` 4.3 | P `single_wave` 4.1 |
| C05 `ss_extreme_break_slash` | 454 | `extreme_break_slash_prepare` 1.1<br>`extreme_break_slash_swing` 3.3 | `converge` 2.1<br>`extreme_break_slash_arc_3_54` 3.2 | — |
| C06 `ss_instant_slash` | 160 | `instant_slash_prepare` 1.1<br>`instant_slash_swing` 2.4 | `instant_slash_arc_2_50` 2.3<br>`echo` 3.1 | L `dash_112` 2.1 |
| C07 `ss_formless_cut` | 210 / 330 / 594 | `formless_cut_prepare` 1.1<br>`formless_cut_swing` 2.4, 2.7, 3.3 | `cross_mark` 2.1<br>`formless_cut_arc_2_60` 2.3<br>`formless_cut_arc_2_180` 2.6<br>`formless_cut_arc_3_144` 3.2 | — |

### 声画 · `preview-bindings`

- 45 次 SFX 有 30 种引用，40 次 VFX 有 37 种引用。B01、B03–08 的 `blade.skill.release.…` 同名双用途。加上 13 位移、2 投射，共 **82 个 `(type, ref)`，75 个不同字符串**；实际触发不能按名字去重，要保留技能、施放轮次、段号与事件序。
- [FX 回放](../fx-runtime/progress.md)已有分技能轨迹和合成短音。[实现](../fx-runtime/fx.js)按毫秒合并，`hitbox` 本身也可提示挥动。A02/A04/A06/A08 仅有判定；A 批仅 A03 明写 `sfx`。缺显式出刀音的组需标明共用、隐式触发或不适用。A15 的 `grip_release` 另需成功结果，不能把免疫或空挥演成喷发。
- 复核 85 次声画请求各自命中哪个实现、挂点、时长、音量/通道、同刻去重与取消清理；缺名、错名或关特效时判定不变。按[音画规范](../sword-soul-skill-vfx-audio/README.md)核对实际结果触发 `Hit`、`Blocked`、`PerfectBlocked`、`Interrupted`、`BreakFailed`、`PlayerHurt`，以及中断、取消、失败静默。程序化音画可作为隔离实现；组级画面变化、模拟结果和单次发声均不能替代逐引用核对。角色层不带剑光，技能不重启 BGM。

### 位移与投射 · `spatial-preview`

- A09、A10 的三次追斩位移、A12 共 5 个 `motionHint:null`。原名中的数字不等于已绑定距离。`ForwardPx` 在 B03/04/05/06 分别为 24、54、76、12，在 B08 两段分别为 88、72；C01/06 的 `DeltaXPx` 为 84、112，仅为段级提示。复核各段朝向、轨迹、墙边与纵深、漏按/取消后停步，按实际位置取样，不能让动画和规则各移一次。
- A11 `wave_runner` 无本体判定，需证实沿地独立推进、遇墙销毁、目标去重与重试清空。C04 `single_wave` 在 829 ms 与近身判定同刻。[C 批](../batch-high/README.md)已有近端 `[0,88]`、远端 `(88,268]`、360 ms 寿命和中断前后演练，需在同版隔离路径复核边界不重判、发出前或同刻取消不生成、发出后可独立消亡。勿将画面波纹视为碰撞。

## 补包之外的送选门槛

1. **规则与输入。** A03 仅正面持守、A07 领域进出替换、A11 独立波、B02 架势均无本体判定，属于 `NO_HITBOX`；另外 26 组为 `CALLBACK_ONLY`。补适用的成功/失败分支证据：A02 抗浮空、A04/A13 分次去重、A05/06/09 空中与落地、A08/A15 抓取免疫及跨职资格、A10/A14 追按与漏按、A12 后跳、B01 连段与 B02 → B03/04/06 派生；B/C 的 `Role` 是定位，需给出可复验输入与前置。保留 B07 249 ms 与 C04 829 ms 的区别，不代决定 A/B 稿。
2. **同版隔离回放。** 汇合时核对三个补包的实际依赖及结果与本页是否同版。逐组记录适用的释放、命中/空挥、受击、格挡、破招、取消和失败路径；不适用项注明理由。核对单独禁用、切招、暂停/重试无残留，原四招与旧房间回放不受影响。D 按条件触发、依赖、重试和禁用验证，不造攻击段。现有浏览器与分包报告未证明这些路径全部连通。复验入口：[页面](README.md)、[动作](../motion-runtime/progress.md)、[计时](../skill-timeline-probe/progress.md)、[桥接](../event-bridge/progress.md)、[D](../batch-passive/README.md)。
3. **送选与后续。** 结构、时间轴、资源引用和隔离回放四项证据齐备后，才由指定汇合组建立待选稿页。完整列出 52 项与版本条件，A15 跨职、C07/D17 超级别、D18–22 未定级；仅排除极·鬼剑术（暴风式）、万剑归宗、万剑极诣·开天斩。现有普攻、追斩、破势、回风守只作基线。待用户明确选择 10 组并留下回执，才可拟正式接入提案。此记录不构成送选、用户决定、正式实装或真人听感验收。
