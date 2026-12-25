# 批次 A：剑魂通用基础主动动作组候选

## 范围

本批覆盖 14 组主动动作和 1 组领域状态。名称参照 [Seicing 剑魂第 3 节技能名对照表](https://seicing.com/html/dnfclass/剑魂.html)；三段斩/三段刃、空中连斩/空之连刃、十字刃/十字斩分别共用同一 ID。该对照表用于核名，不能确认某一特定客户端的学习资格。本批不含三个觉醒大技能，也不替用户选择最终 10 组。

## 映射规则

从工程根运行 `python .agents/plans/sword-soul-skill-options-20261225/batch-common/build.py`。脚本核对 `skills.csv`，生成 [15 份规则 JSON](rules/) 和 [时间轴](timeline.json)，并调用相邻规则包的 `verify_rule_candidate.py`。`skillId` 连接两者，`segments[].anim` 对应 `phases[].anim`。预览事件毫秒 = `startMs + durationMs × at`，不含命中顿帧；全程取完整连按、满足前置的示例路径。时间、位移和判定框为本项目原创试播值；伤害、冷却、消耗和取消窗口的 0 是未定占位，`placeholder=true`。每组独立加载，不写正式四表。

`SkillTimeline.cs` 目前只消费启用的 `hitbox`。因此 `lunge`、`projectile`、`vfx`、`sfx` 仅是候选事件；防御、抓取、领域、追加输入、空中与落地门槛通过 `gate` 和 `branch` 记录。它们不是 `SkillEvent.Type` 枚举，也不是已实现的规则。`Skill.Guard` 指霸体，不能用来当格挡开关。`lab_` 资源名只作段关联，不声称已有角色帧、音频或特效素材。

## 15 组候选

| # | 技能 | 隔离 ID | 核心读法 | 段/事件草案 | 资源需求 |
|---:|---|---|---|---|---|
| 1 | 上挑 | `swordsman_uppercut` | 原地短起手，近身上挑并抬高目标 | startup → active(hitbox, upward) → recovery | 3–5 帧角色动作；可选上挑 VFX |
| 2 | 三段斩 | `swordsman_triple_slash` | 每次追按再向前斩一次 | step1/2/3 各 lunge+hit → 制动 | 3 斩击段；墙边截短规则 |
| 3 | 银光落刃 | `swordsman_silver_airdrop` | 空中压剑俯冲，触地发出圆形冲击 | 收身 → 俯冲触地 → 收招 | 俯冲/落地帧、落地尘与命中波纹 |
| 4 | 格挡 | `swordsman_block` | 立剑正面防御，持守期间有效 | 抬剑 → 持守 → 卸力 | 站姿防御帧；与现有回风守规则分开 |
| 5 | 空中连斩 | `swordsman_air_combo` | 空中最多两次横斩，落地后收招 | air_start → slash1(hit) → slash2(hit) → land | 空中姿态和落地帧；需空中输入门槛 |
| 6 | 后跳斩 | `swordsman_backstep_slash` | 先后跳再向前斩，形成脱离/反打 | backstep(lunge back) → slash(hit) → recovery | 后跳与斩击衔接姿态；不自动追踪 |
| 7 | 连突刺 | `swordsman_thrust` | 短距离多段直刺，命中框窄 | thrust_start → thrust(hit×2) → recovery | 枪线/剑尖接触帧；多段去重 |
| 8 | 鬼斩 | `swordsman_ghost_slash` | 聚势横斩，前方矩形判定 | 聚势 → 横斩 → 收招 | 蓄力姿态、暗色 VFX、独立音效 |
| 9 | 月光斩 | `swordsman_moon_slash` | 横斩后追按上弧 | 蓄势 → 平切 → 上弧 → 收招 | 弧线特效；需正反方向镜像 |
| 10 | 裂波斩 | `swordsman_wave_grab` | 近身抓取/挑空，命中后短暂控制 | reach → grab(hitbox) → throw/control → recovery | 抓取命中与失败分支；Boss 免疫标志 |
| 11 | 地裂·波动剑 | `swordsman_ground_wave` | 地面直线波，低位远程命中 | 起手 → 离手生成 projectile → 收招 | 脱手波实体、地面贴图、碰撞生命周期 |
| 12 | 崩山击 | `swordsman_crash_strike` | 跳起下砸，落点范围伤害并击退 | leap → descend → impact(hitbox,circle) → recovery | 跳跃/落地姿态、冲击尘、击退事件 |
| 13 | 刀魂之卡赞 | `swordsman_kazan_field` | 落地领域，同源不可叠层 | 定位 → 落印 → 脱手 | 地面边界、进出标记和替换清除夹具 |
| 14 | 十字刃 | `swordsman_cross_cut` | 横切和竖切分别命中，交点无额外伤害 | 提刃 → 横 → 竖 → 收 | 横竖姿势、交点闪光与分段音头 |
| 15 | 嗜魂之手 | `swordsman_soul_grip` | 跨职候选；未取得资格不施放，免疫时不喷发 | 探手 → 抓取检查 → 有效喷发 → 收 | 探手与握拳姿势、释放气流、抓取失败夹具 |

## 共通验收

1. 角色朝向只由 `Facing` 决定，技能不会自动吸附目标。
2. 释放门槛见 `timeline.json`，MP、冷却和取消窗口见各份规则；输入占位用试播触发，不占用正式键位。
3. 位移类技能按规则段推进，动画不能自行改变角色位置。
4. 多段命中按事件序号去重；抓取、投射物和护盾等特殊语义必须保留失败/免疫分支。
5. 先做动作节奏与判定预览，再由用户选择最终 10 组；本批不接入正式工程。

## 版本口径

本表按项目“90 级风格剑魂”做技能候选整理。不同 DNF 客户端对通用鬼剑士技能的等级、前置和名称可能不同，正式实现前以项目技能树冻结表为准。
