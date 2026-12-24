# 配置表

`Config/` 下是运行时配置的**源表**（CSV，UTF-8 无 BOM）。M1 使用技能四表与敌人两表；M2 再增加成长、物品、配方、修饰器、掉落、地下城与强化七表。改完表后跑一次导表脚本，同步生成 Unity 和网页运行时配置。

```powershell
# 在 dnf_pixel 根目录
node Tools/export-config.mjs            # 校验并导出
node Tools/export-config.mjs --check    # 只校验，不写文件
```

导出产物：

| 文件 | 用途 |
| --- | --- |
| `Assets/Data/CombatConfig.json` | `Main.unity` 引用的 TextAsset；`animations` 和 `skills` 使用带 `id` 的数组，方便 `JsonUtility` 反序列化 |
| `prototype/data/config.json` | 工具 / 服务端 / 未来引擎使用 |
| `prototype/data/config.js` | 浏览器 `file://` 直接 `<script>` 加载（`window.GAME_CONFIG`）——`fetch` 读本地 JSON 会被 CORS 拦，所以多出一份 JS 形式 |

**任何校验失败都会打印原因并 exit 1，不会覆盖旧的导出结果**（先全量校验、后一次性写出）。表头必须按顺序匹配，`Id` 唯一，枚举/数值/引用完整性都会校验。

> 用 Excel 打开若中文乱码：用「数据 → 从文本/CSV」选 UTF-8 导入；保存时选「CSV UTF-8」。别用 GBK 另存。

## 表与关系

```
Animation.csv  （动画：帧序列 + 单帧时长）
      ▲
      │ Anim 引用
Skill.csv ──1:N──► SkillSegment.csv ──1:N──► SkillEvent.csv
（技能主表）        （时间轴上的段）          （段内的帧事件）

Enemy.csv ──1:N──► EnemyAttack.csv
（敌人基础值）      （预警 / 判定 / 恢复与阶段）
```

- **Segment 是时间轴的最小单元，也是护石改造的最小单位**：`durationScale`（加速）、`carrier`（脱手）、段内事件（多段变单段）都挂在段 / 事件上。
- 一个技能必须至少有 1 段，段序号 `Index` 从 1 连续递增，最后一段 `Chain=end`。
- 事件用 `At`（0~1，段内归一化）定位：**段加速时段内事件会按比例一起前移**。

## Animation.csv

| 列 | 说明 |
| --- | --- |
| `Id` | 动画 Id（唯一，段表用 `Anim` 引用） |
| `Frames` | 帧序列，多帧用 `\|` 分隔，如 `walk_0\|walk_1\|walk_2\|walk_3` |
| `FrameMs` | 单帧停留毫秒，> 0。动画自然时长 = 帧数 × FrameMs |
| `Loop` | 0 / 1 |
| `Note` | 备注（可空） |

## Skill.csv（技能主表）

| 列 | 说明 |
| --- | --- |
| `Id` | 技能 Id（唯一，小写下划线） |
| `Name` | 显示名 |
| `Class` | 所属职业 |
| `Kind` | `active`（主动）/ `passive`（被动）/ `buff` / `summon` |
| `Cooldown` | 冷却秒数，≥ 0 |
| `Mp` | 消耗，≥ 0 |
| `Charges` | 充能次数，≥ 1 |
| `Target` | `direction`（方向）/ `enemy` / `self` / `ground` |
| `Facing` | `cursor` / `target` / `input` |
| `MoveAllowed` | 施放中可移动？0/1 |
| `Interruptible` | 可被打断？0/1 |
| `Guard` | 施放中霸体？0/1 |
| `OverrideSlots` | 未来护石可覆写的字段白名单，`\|` 分隔（2.0 用） |
| `Note` | 备注 |

## SkillSegment.csv（技能段）

| 列 | 说明 |
| --- | --- |
| `SkillId` | 属于哪个技能（必须存在于 Skill.csv） |
| `Index` | 段序号，从 1 连续递增 |
| `Id` | 段名（技能内唯一），如 `windup` / `strike` / `recovery` |
| `Anim` | 引用的动画 Id（必须存在于 Animation.csv） |
| `DurationScale` | 段时长倍率，> 0（护石"加速"改这里） |
| `Carrier` | 谁来演这一段：`actor`（角色本体）或 `entity:<id>`（脱手后的持续实体） |
| `Chain` | `next`（播完进下一段）/ `end`（技能结束） |
| `CancelWindow` | 仅 `end` 段可填：收招结束前多少秒内可衔接下一次施放（≥ 0，可空；仍需冷却结束） |

## SkillEvent.csv（段内事件）

| 列 | 说明 |
| --- | --- |
| `SkillId` | 技能 Id |
| `SegmentIndex` | 段序号（对应 SkillSegment 的 `Index`） |
| `Index` | 段内事件序号，从 1 开始（唯一） |
| `At` | 段内归一化时间，0~1（如 0.35 = 段进行到 35% 时触发） |
| `Type` | `hitbox` / `vfx` / `sfx` / `lunge` / `invuln` / `projectile` |
| `Shape` | 仅 hitbox：`rect` / `circle` |
| `SizeW` / `SizeH` | 仅 hitbox：判定框宽高，> 0 |
| `OffsetX` / `OffsetY` | 仅 hitbox：判定框中心相对角色脚底的偏移；x 正向为朝向，**y 向上为负** |
| `Damage` | 仅 hitbox：伤害，≥ 0 |
| `HitstopMs` | 仅 hitbox：命中顿帧毫秒，≥ 0（可空 = 0） |
| `Active` | 0/1，是否启用（护石"多段变单段"改这里） |
| `Ref` | 可选：特效/音效等资源引用 |

## Enemy.csv

| 列 | 说明 |
| --- | --- |
| `Id` | 敌人定义 Id（唯一） |
| `Name` | 中文显示名 |
| `Kind` | `watcher`（巡山偶）/ `thrower`（抛石偶）/ `boss`（守门人） |
| `MaxHp` / `MoveSpeed` | 最大生命、水平移动像素每秒；速度必须 > 0 |
| `DepthWeight` | 纵深移动相对水平速度的权重，范围 `(0,1]` |
| `Radius` / `DepthRadius` | 占据宽度与纵深半径 |
| `PhaseThreshold` | Boss 进入第二阶段的剩余生命比例；非 Boss 必须为 0 |
| `Attacks` | 以 `\|` 分隔的招式 Id，必须存在于 `EnemyAttack.csv` 且归属同一敌人 |

## EnemyAttack.csv

| 列 | 说明 |
| --- | --- |
| `EnemyId` / `Id` / `Name` | 所属敌人、全局唯一招式 Id、显示名 |
| `Shape` | `line`（锁定纵深线的横向冲锋）或 `circle`（锁定落点） |
| `WarningMs` / `ActiveMs` / `RecoveryMs` | 预警、判定、后摇时长；所有判定状态由这组规则推进 |
| `Damage` | 命中伤害 |
| `RangeX` / `RangeDepth` | 锁定范围或冲锋纵深容差 |
| `Speed` | 冲锋像素每秒；`line` 招式必须 > 0 |
| `Interruptible` | 预警期间是否可被破势打断 |
| `Phase` | 从第几阶段开始可用（1 或 2） |
| `WallStun` | 冲锋到达场地边界后是否进入撞墙硬直 |

## 当前数据

- `Animation.csv`：待机、走路、普攻、追斩、破势与回风守共 14 条时间轴。新增动作名是**规则占位名**，不代表正式动作帧已完成。
- `Skill.csv`：普攻、追斩、破势、回风守四项。
- `SkillSegment.csv`：四项技能共 12 段；回风守前段为 150ms 精准窗口，后段为基础格挡。
- `SkillEvent.csv`：普攻 12、追斩 18、破势 20 三个命中事件；消耗、冷却和特殊语义由技能和规则核心共同消费。
- `Enemy.csv`：巡山偶 70 HP、抛石偶 55 HP、双阶段守门人 240 HP（半血换阶段）。
- `EnemyAttack.csv`：巡山冲撞、抛石落点、守门冲撞、不可打断的短距砸击、二阶段撞墙冲锋。

## M2 成长表

M2 七张表与战斗六表一起接受全量校验；任一引用、唯一性、数值范围或枚举错误都会让整个导出失败，旧 JSON/JS 不被覆盖。Unity 输出仍以数组保存（由 `JsonUtility` 读取），网页/工具输出保留同类字段。

| 表 | 字段 | 约束与用途 |
| --- | --- | --- |
| `CharacterProgression.csv` | `Id,Level,ExpToNext,BaseHp,BaseMp,BaseAttack,Unlocks` | 当前完整且连续定义 Lv.1–10；1–9 级经验必须 > 0，10 级为 0；`Unlocks` 引用现有技能、配方或 `equipment.accessory`。 |
| `Item.csv` | `Id,Name,Kind,Slot,Rarity,RequiredLevel,BaseStats,EffectIds,RecipeId` | `Kind=equipment/material`；M2 装备槽为 `weapon/top/boots/accessory`，三档稀有度 `common/rare/epic`；装备必须 8–12 件；属性写作 `MaxHp:+15\|Defense:+8`。 |
| `Recipe.csv` | `Id,OutputItem,MaterialCosts,GoldCost,UnlockFlag,Repeatable` | 输出必须是装备；材料必须是 material；成本写作 `iron_ore:2\|ash_wood:1`；`UnlockFlag` 必须能在等级解锁中找到；M2 当前三条配方均一次性。 |
| `Modifier.csv` | `Id,Trigger,Condition,Operation,Value,Cap` | 触发器 `Build/BasicHit/ChaseHit/PerfectBlock`；条件为空或 `HpAbove:1~100` / `HpBelow:1~100`；操作为受支持枚举，非事件操作只能用于 Build；`Cap` 防叠加无限增长。 |
| `DropTable.csv` | `Id,Room,EntryKind,Entry,Weight,Quantity,Guarantee,FirstClearOnly` | 三层都要求保底经验与随机池；item 引用必须存在；固定种子在等权/权重表上可复现；首通行由已领取集合和请求号防重。 |
| `DungeonRoom.csv` | `Id,Layer,Name,RequiredLevel,RequiredFlag,SeedSalt` | 必须连续定义 1–3 层；需求等级必须存在；RequiredFlag 必须能由等级、配方或武器强化解锁；SeedSalt 参与可保存种子派生。 |
| `Enhancement.csv` | `FromLevel,ToLevel,AttackBonus,MaterialCosts,GoldCost,SuccessChance,FailureLoss` | 必须连续覆盖武器 0→1→2→3；成功率在 `(0,1]`；M2 `FailureLoss` 只允许 `materials_only`，即失败不碎装、不掉级。 |

当前 M2 数据：

- `CharacterProgression.csv`：完整 Lv.1–10；基础生命 100→240、MP 100→175、攻击 10→30。Lv.2 解锁饰品槽，Lv.3 解锁暮铁长剑配方，Lv.5 解锁灰铸胸甲配方。
- `Item.csv`：11 件装备与 4 种材料。四类槽位均有小样；普通/稀有/史诗三档可测试。M3 新增 `bell_cord`（暮铃铜丝绳）作为两条修复路线共享的首通保底关键材料。
- `Recipe.csv`：暮铁长剑、灰铸胸甲、逐风战靴三条一次性配方。
- `Modifier.csv`：普攻回蓝（含高血条件）、追斩返冷却、精准格挡后破势、牺牲防御换冷却七项固定规则。
- `DropTable.csv`：三层均有确定性经验、推进材料和仅一次随机池；第一、二层保底合计正好到达 Lv.3，且足以制作暮铁长剑并强化到 +1。
- `DungeonRoom.csv`：第一层 Lv.1；第二层 Lv.2 且已解锁饰品；第三层 Lv.3 且已有 `weapon.enhancement.1`。
- `Enhancement.csv`：+0→+1 必成，+1→+2 为 75%，+2→+3 为 50%；每级成本、攻击增量与成功率均从表读取，失败只消耗当次材料。

导表 `--check` 当前统计应包含：等级 10、装备 11、配方 3、强化 3 段。

## M3 世界表

M3 再增加三张源表，并与战斗、成长表一起全量校验；引用不存在、坐标越界、互斥路线缺少来源或修复材料类型错误都会阻止导出覆盖。

| 表 | 字段 | 约束与用途 |
| --- | --- | --- |
| `WorldArea.csv` | `Id,Name,Palette,Description,Bounds,EntryX,EntryY,Backdrop` | `Bounds=minX\|minY\|maxX\|maxY`；入口必须在边界内；M3 必须包含 `dusk_town`、`mountain_road`、`old_tower`。 |
| `WorldInteractable.csv` | `Id,Area,Kind,Name,X,Y,Prompt,RequirementKind,RequirementValue,RequirementAmount,RequirementFlag,OutcomeKind,OutcomeValue,OutcomeFlag,Description,ConfirmText,SuccessText` | `Kind=facility/repair/clue/npc`；需求 `none/item/flag/level`；结果 `panel/rest/repair/clue/none`；修复必须消耗 material，且结果只能为 `bridge/clock`。 |
| `WorldRoute.csv` | `Id,Area,Name,Layer,RequiredChoice,RequiredFlag,EntryFlag,Mode,Description,SuccessText` | `RequiredChoice` 为空、`bridge` 或 `clock`；模式 `standard/boss_direct/boss_bell`；必须同时有修桥直达与修钟敲铃两种首领路线。 |

当前 M3 数据为 3 个区域、9 个交互点和 3 条路线。六个城镇功能点为道场、公告栏、工坊、仓库、旅馆和山门；断桥/钟楼是互斥修复；塔下裂墙给出隐藏事件线索。`bell_cord` 在第一层首通保底 1 根，不依赖随机掉落。

训练房继续只消费原有普攻数据；v0.2/M1 独立切片的 `BattleSimulation` 另外消费四项技能、MP/冷却、敌人移动与招式表。当前普攻仍在 200 + 140 × 0.35 = 249 ms 触发，未命中则没有顿帧。键盘出招锁定按键时朝向；鼠标左键锁定光标所在侧。

正式动作帧尚未完成：道场继续用待机合图、位移、倾身和剑光占位；M1 切片用原创几何敌人轮廓和剑士合图演出，并在 HUD 标注“动作占位”。六帧待机继续由 `Hero.prefab` 自己驱动。分别运行 `Tools/Tests/Run-TrainingTests.ps1` 与 `Tools/Tests/Run-CombatTests.ps1` 可验证 M0 回归和 M1 规则；若主动修改基准数值，请同步调整对应期望值。
