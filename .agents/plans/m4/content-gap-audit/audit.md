# M4 内容缺口审计（只读）

日期：2026-12-25（上海）  
工程：`D:\dnf`，`master`，`ffbfc53`  
范围：正式 `Config/`、`Assets/Art/Characters/`、M4 隔离候选报告；本任务没有修改正式工程、CSV、旧包或玩家档。

## 结论

当前严格门槛仍未通过：

- **M4 隔离候选：30 个阻断** = 28 个动画帧缺失 + `Quest.csv` 缺失 + `Reward.csv` 缺失。
- **正式 M3：19 个阻断** = 16 个缺帧 + 2 张任务表缺失 + `gatebreaker_edge` 无来源。
- M4 候选中已经有 `recipe:gatebreaker_edge`，但它只存在于隔离候选，不能替代正式 `Config/` 的来源，也不能自动放行正式工程。

“导表通过”不能替代这项检查。必须补齐真实帧、提供真实任务/奖励表，并为正式物品来源建立可复查链路后，严格退出码才会归零。

## 复现命令

在工程根 `D:\dnf` 执行：

```powershell
node Tools/export-config.mjs --check
node .agents/plans/m4/content-node/validate.mjs --require-quests --json
node .agents/plans/m4/data-bridge/audit.mjs --strict
```

本次实测：

- `export-config.mjs --check`：退出 0。
- `content-node/validate.mjs --require-quests --json`：退出 1，19 个正式 M3 错误。
- `data-bridge/audit.mjs --strict`：退出 1，候选 30 个错误；`exportsEqual=true`，说明导表一致性通过，但内容门仍未通过。

原始输出保存在：

- [`content-node-strict.txt`](../../../tmp/m4-content-gap-audit/content-node-strict.txt)
- [`data-bridge-strict.txt`](../../../tmp/m4-content-gap-audit/data-bridge-strict.txt)

## 28 个动画帧缺口（M4 候选与正式动作门共用）

全部都是 `Config/Animation.csv` 的帧名在 `Assets/Art/Characters/` 递归目录中找不到同名 PNG。21 个条目还带有显式“占位动作名”，即使临时出现同名文件也不能消除占位状态；必须交真实、可验收的角色帧并移除占位标记。

| 组别 | Animation.csv 行 | 帧名 | 数量 | 阻断 | 责任候选 |
|---|---:|---|---:|---|---|
| 走路 | 3 | `swordsman_walk_0..3` | 4 | P0 | 角色移动帧负责人 |
| 普攻 | 4–6 | `swordsman_atk_windup`, `swordsman_atk_strike`, `swordsman_atk_recovery` | 3 | P0 | 普攻三段负责人 |
| 追斩 | 7–9 | `swordsman_chase_dash`, `swordsman_chase_strike`, `swordsman_chase_recovery` | 3 | P0 | 追斩技能帧负责人 |
| 破势 | 10–12 | `swordsman_break_windup`, `swordsman_break_strike`, `swordsman_break_recovery` | 3 | P0 | 破势技能帧负责人 |
| 回风守 | 13–15 | `swordsman_guard_perfect`, `swordsman_guard_hold`, `swordsman_guard_recovery` | 3 | P0 | 格挡/回风守帧负责人 |
| 旋风 | 16–18 | `swordsman_whirlwind_windup`, `swordsman_whirlwind_sweep`, `swordsman_whirlwind_recovery` | 3 | P0 | 旋风技能帧负责人 |
| 招架 | 19–21 | `swordsman_parry_draw`, `swordsman_parry_riposte`, `swordsman_parry_recovery` | 3 | P0 | 招架技能帧负责人 |
| 天落 | 22–24 | `swordsman_skyfall_windup`, `swordsman_skyfall_strike`, `swordsman_skyfall_recovery` | 3 | P0 | 天落技能帧负责人 |
| 刃风 | 25–27 | `swordsman_edge_storm_windup`, `swordsman_edge_storm_wave`, `swordsman_edge_storm_recovery` | 3 | P0 | 刃风技能帧负责人 |

当前已存在的 `Idle/swordsman_idle_0..3.png` 只覆盖待机，不能替代上述帧。`IdleV2/hero_idle_*`、运行时合成图、单姿手持图和剑光特效也不计入同名帧来源。

## 任务与奖励表

| 文件 | 当前状态 | 阻断 | 需要的交付 |
|---|---|---|---|
| `Config/Quest.csv` | 不存在 | P0 | 按 `content-node` 契约提供 `Id,EntryId,ResultFlag,RewardId`；入口必须指向 `WorldInteractable.Id`，结果标记与领取号唯一且非空，不能用任务自身奖励解锁自身 |
| `Config/Reward.csv` | 不存在 | P0 | 按契约提供独立明细号、`RewardId`、`EntryKind`、`Entry`、正整数 `Quantity`；同一 `RewardId` 可合并多行，引用的物品/经验必须真实存在 |

两张表必须一起交付并通过 `--require-quests`；只补一张、空表或缺列都继续阻断。任务表不能替代首章路线的领取台账、幂等和存档事务验证。

## `gatebreaker_edge` 来源审计

- 正式 [`Config/Item.csv`](../../../../Config/Item.csv) 第 5 行定义了 `gatebreaker_edge`，但正式 [`Config/Recipe.csv`](../../../../Config/Recipe.csv) 没有同 ID 配方，正式掉落表和正式任务表也没有来源；`content-node` 因而报 `NO_SOURCE`。
- 正式 M3 检查的唯一新档特例是 `worn_sword`，不能推导出 `gatebreaker_edge` 的来源。
- 隔离候选在 `../data-bridge/candidate/Config/Recipe.csv` 增加了 `gatebreaker_edge -> gate_shard:1`，并在 `FirstClear` 记录 C1-04 的 `gate_shard` 保底；这证明候选有一条可审计链路，但不等于已改正式表。
- 放行前必须明确唯一来源策略（配方、首胜、掉落或任务之一/组合），核对等级、材料、重复领取和旧档迁移，并让正式检查读到这条链路。不能只改名、只在隔离候选里存在或用占位任务消错。

**当前正式阻断等级：P0。** 这是正式接入和发布的硬门槛；不应在缺口未清零时派正式内容修复合入主工程，也不能把 M4 候选称为发布可用。

## 非本次主阻断的检查差异

直接用旧检查器读取 M4 扩展候选时还会显示 `UNLOCK/UNKNOWN/INSUFFICIENT_SOURCE/NO_SOURCE`，原因是旧检查器不认识 `Slot/FirstClear/Ascension/Preset` 等扩展表。`data-bridge` 已用适配导表器重新检查，候选剩余的真实阻断仍是 28 帧和两张任务表。旧检查器差异需在正式检查器合并时处理，不能通过关闭严格模式掩盖。

## 不做事项

本审计不生成占位帧、不创建任务奖励、不改正式 CSV、不把候选复制回工程、不改数值/时钟/玩家档，也不替用户选择 I1 物品稿。后续内容负责人完成隔离交付后，应重新运行上述三条命令并保存新的退出码与报告。


