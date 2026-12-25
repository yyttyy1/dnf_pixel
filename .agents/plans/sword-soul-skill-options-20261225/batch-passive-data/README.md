# 批次 D：剑魂被动、姿态与武器分支

本批次记录非觉醒的被动、BUFF、姿态和武器精通接口。它们不自动占用用户后续选择的 10 个主动技能组名额；若某个版本把其中一项视为觉醒被动，按 `REVIEW_VERSION_GATE` 暂缓正式接入。

## 设计边界

- 被动和武器精通优先落在角色构筑/解锁数据，不强行制作完整动作帧。
- `流心` 是姿态入口，`流心·狂` 是短或长持续的增益状态；视觉只需轻量起式、状态图标和取消反馈。
- `破极兵刃` 是主动开启的增益技能，保留短起手和状态反馈，但不把它计入 10 个“战斗大技能”候选。
- 伤害、暴击、冷却、MP 与武器切换效果必须走现有 `Modifier.csv` / `CombatBuild` 能表达的枚举；无法表达的特殊效果先记录为规则提案，不改正式规则核心。

## 候选表

| ID | 名称 | 类别 | 规则接口 | 动作需求 | 版本状态 |
|---|---|---|---|---|---|
| `swordsman_weapon_mastery` | 武器奥义 | 被动 | 允许多种武器精通并提供统一技能倍率入口 | 无完整动作；装备/状态图标 | 90 版本常见，待项目技能树确认 |
| `swordsman_lightsaber_mastery` | 光剑精通 | 武器被动 | 攻速、硬直、光剑专属技能修正 | 装备切换反馈可选 | `REVIEW_VERSION_GATE` |
| `swordsman_katana_mastery` | 太刀精通 | 武器被动 | 攻速/暴击/拔刀类修正 | 无 | `REVIEW_VERSION_GATE` |
| `swordsman_short_sword_mastery` | 短剑精通 | 武器被动 | 里鬼/剑气/短距判定修正 | 无 | `REVIEW_VERSION_GATE` |
| `swordsman_great_sword_mastery` | 巨剑精通 | 武器被动 | 伤害、蓄力、后摇修正 | 无 | `REVIEW_VERSION_GATE` |
| `swordsman_blunt_mastery` | 钝器精通 | 武器被动 | 眩晕/冲击/浮空修正 | 无 | `REVIEW_VERSION_GATE` |
| `swordsman_weapon_control` | 武器节制/武器控制 | 被动 | 武器耐久或切换惩罚开关（按项目是否保留耐久） | 切换提示 | `REVIEW_VERSION_GATE` |
| `swordsman_flow_stance` | 流心 | 姿态入口 | 为刺/跃/升提供前置状态与取消窗口 | 1–2 帧起式、姿态图标 | 已列入候选接口 |
| `swordsman_flow_rage` | 流心·狂 | BUFF | 流心系技能伤害/速度/资源修正 | 轻量开启动作、状态循环 | 90 版本常见，待数值确认 |
| `swordsman_break_limit_blade` | 破极兵刃 | 主动 BUFF | 基础攻击、暴击或剑气倍率；持续时间与刷新规则 | 起手、光环/刀光状态、结束反馈 | `REVIEW_VERSION_GATE` |
| `swordsman_iron_cut` | 斩铁式 | 被动/团队接口 | 破防或暴击相关效果；避免直接复制原作减防数值 | 无完整动作；敌人状态图标 | `REVIEW_VERSION_GATE` |
| `swordsman_extreme_sword_art` | 极神剑术 | 被动 | 高阶技能倍率、拔刀/剑气标签统一修正 | 无完整动作；高阶状态标记 | `REVIEW_VERSION_GATE` |
| `swordsman_shadow_hand` | 神影手 | 被动/武器切换 | 切换武器或收招衔接时提供短窗口效果 | 切换/残影提示可选 | `REVIEW_VERSION_GATE` |

## 建议数据映射

正式接入前，建议增加独立的构筑定义（暂不写入正式 CSV）：

```text
PassiveId,Name,Kind,UnlockLevel,RequiresWeapon,ModifierIds,Toggle,Note
swordsman_weapon_mastery,武器奥义,passive,15,,modifier.weapon_mastery,,多武器精通入口
swordsman_lightsaber_mastery,光剑精通,weapon_passive,20,lightsaber,modifier.lightsaber,,待版本核定
swordsman_flow_rage,流心·狂,buff,30,,modifier.flow_rage,1,状态持续与刷新待核
swordsman_break_limit_blade,破极兵刃,buff,25,,modifier.break_limit_blade,1,主动开关
```

这些字段只是候选接口；当前 `Modifier.csv` 只接受既有触发器和操作枚举，不能因为本批次直接添加未知枚举。若效果需要“只对带剑气标签的技能生效”或“切换武器时重置连段”，先在计划中登记，再由规则核心另行提案。

## 解锁和存档边界

1. 角色达到解锁等级后写入 `unlockedSkills` 或被动标记；未解锁时不能从技能槽、装备预设或房间快捷键触发。
2. 武器精通随当前装备武器生效，卸下/切换立即重建 `CombatBuild`，不把上一把武器的倍率带入下一场。
3. BUFF 状态属于战斗房运行状态；失败重试清除剩余持续时间，长期存档只保存已解锁和技能等级，不保存房内剩余计时。
4. 团本标准线同步基础属性时，保留技能形态和职业分工；被动不能偷偷改变同步后的基础生命/攻击上限。

## 验收清单

- 逐项确认五种武器切换、卸下、重进房间和重启后的精通状态。
- `流心·狂`、`破极兵刃`开关、刷新、死亡/失败重试和设置菜单退出不串状态。
- 被动对普通攻击、流心、拔刀、剑气、多段技能的作用范围可在 HUD 或调试构建显示，并能由固定回放复现。
- 不把被动图标、刀光或音效当成主动技能完成证据；完整动作帧仍由相应主动批次负责。
- 任何减防、暴击、持续时间或武器差异数值先经过用户/主会话定稿，候选阶段不写入正式数值表。
