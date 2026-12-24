# 配置表

`Config/` 下是运行时配置的**源表**（CSV，UTF-8 无 BOM）。改完表后跑一次导表脚本，同步生成 Unity 和网页运行时配置。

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

## 四张表与关系

```
Animation.csv  （动画：帧序列 + 单帧时长）
      ▲
      │ Anim 引用
Skill.csv ──1:N──► SkillSegment.csv ──1:N──► SkillEvent.csv
（技能主表）        （时间轴上的段）          （段内的帧事件）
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

## 当前数据

- `Animation.csv`：`idle`、`walk`（4 帧循环）、`atk_windup`、`atk_strike`、`atk_recovery`
- `Skill.csv`：`swordsman_basic_attack`（普通攻击，3 段：起手 / 挥砍 / 收招）
- `SkillSegment.csv`：上面那个技能的 3 段
- `SkillEvent.csv`：`strike` 段 35% 处的 1 个 hitbox 事件（72×52，前偏 40，上偏 30，伤害 12，顿帧 70ms）

训练房用 `Animation.csv` 控制走路节奏和技能段时长，用 `SkillEvent.csv` 中启用的 `hitbox` 做判定。当前普攻在 200 + 140 × 0.35 = 249 ms 触发，未命中则没有顿帧。键盘出招锁定按键时朝向；鼠标左键锁定光标所在侧。其他事件、脱手实体、消耗与护石字段为预留。

正式动作帧在 `Main Camera → Training Game → Action Frames` 中按精灵名匹配；缺少对应帧时用待机合图做动作占位。六帧待机继续由 `Hero.prefab` 自己驱动。运行 `pwsh -NoProfile -File Tools/Tests/Run-TrainingTests.ps1` 可验证当前基准节奏与训练房流程；若主动修改基准数值，请同步调整对应期望值。
