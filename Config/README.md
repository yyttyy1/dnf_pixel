# 配置表

`Config/` 下是运行时配置的**源表**（CSV，UTF-8 无 BOM）。M1 使用六张表：玩家技能四表，以及敌人定义/招式两表。改完表后跑一次导表脚本，同步生成 Unity 和网页运行时配置。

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

训练房继续只消费原有普攻数据；v0.2/M1 独立切片的 `BattleSimulation` 另外消费四项技能、MP/冷却、敌人移动与招式表。当前普攻仍在 200 + 140 × 0.35 = 249 ms 触发，未命中则没有顿帧。键盘出招锁定按键时朝向；鼠标左键锁定光标所在侧。

正式动作帧尚未完成：道场继续用待机合图、位移、倾身和剑光占位；M1 切片用原创几何敌人轮廓和剑士合图演出，并在 HUD 标注“动作占位”。六帧待机继续由 `Hero.prefab` 自己驱动。分别运行 `Tools/Tests/Run-TrainingTests.ps1` 与 `Tools/Tests/Run-CombatTests.ps1` 可验证 M0 回归和 M1 规则；若主动修改基准数值，请同步调整对应期望值。
