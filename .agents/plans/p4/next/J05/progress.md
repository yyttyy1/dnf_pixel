# J05 · v0.71 操作回归｜2026-12-26 上海

**离线规则通过，合流时需带 [short-tap.patch](short-tap.patch)。** 原三渡候选在两个逻辑帧之间按下并松开方向和位移键，会朝反方向出招。独占副本已复现并修复。未新增招式。根工程和旧包未写入，未开 Unity 或 Player，未提交。工程 `D:/dnf`，核对时 `master` / `0ae590c`；唯一工程输入为 `dispatch.md` 所列 `source.zip`，`sources.sha256` 的 SHA-256 为 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8`，读取文件逐一验哈希。

**复跑**：根目录 `python .agents/plans/p4/next/J05/run.py`，需 Python 3、Git、pwsh 7.4+ 和该基线。读取 [run.py](run.py)、[run.ps1](run.ps1)、[Replay.cs](Replay.cs)，与 [实测输出](results.txt) 对照。每轮在包内忽略的 `.work/` 新建独占目录，分别用新进程编译未修候选 `original`、关闭候选的根快照 `off`、启用候选并打补丁 `on`。开关是两套编译输入，非新增游戏设置。角色与改键均为隔离合成档。输出各套源指纹（按路径排序，拼接相对路径、LF 与单文件 SHA-256 原始摘要，再取 SHA-256；范围为战役 Runtime C# 源集合及 Campaign.json，非完整构建）。

| 验证输入 | 实际结果 |
|---|---|
| `C1-01` 初始朝右，左+E 4 ms，全部松开 5 ms，补齐 27 tick | 原候选 `X=420`；修后 `X=140`。冷却中短按无额外步行，失焦后再向右可达 `420` |
| 默认 `C` 与 `Q+C`，空中再跳、借风空中到期 | 普通峰值 47.99 px / 67 个空中样本，高跳 104 px / 96；`BattleHeroPose` 时间均在跳跃片段内；到期后本跳不变，下一跳普通 |
| 三渡第 1、8、35 tick 按右、左、上+E，末段再按 | 27+27+36 tick，`(280,500)→(420,500)→(280,500)→(280,424)`，只扣 12 MP，冷却 480 tick。过早续按、第四段、11 MP 均未发动；失焦清待续按，已出手段冻结后收完，不退消耗 |
| 用 `off` 写旧 v1：跳 Q、交互 E、格挡 W、重试 V，再由 `on` 读取 | 23 项保留，旧文件初读文本未改，借风 B、位移 T。冲突取消、交换、重读通过；自然战败旧 R 无效，V 与位移同按重试无串键 |
| 独立召唤试炼 `A` 起战、`E` 瞬移、`C` 跳、`Z` 护阵 | 第 6 tick 未移、第 7 tick `168→344`，闪过落锤，墙边受限、无方向反跳和冷却通过。护阵第 108 tick 挡住、109 tick 受击。震波普通跳 40 扣 36 HP，高跳 86 或护阵免伤。旧改键 B+Q、E、T、V 分别生效；重试清伙伴、跳、瞬移、护阵及冷却，无战役发奖 |
| 无机动动作、不改血量，`BattlePilot` 经 `InputRouter` 和 `CampaignControls` 走首章选路、战斗、交付、重读 | `off/on` 各普通 4 战 3283 tick，桥、钟各 2 战 1213 tick，每路守门人 Lure 228 tick，10 级 1880 XP、9 笔、下一站 `C2-01`；六趟均通过。两套三路逐 tick 角色、敌人及铃状态记录一致，SHA-256 `6a97eaf3490b0fdea1727a8b729048427abaf77bef27976ac83efa63956fbbc6` |

**J07 接线与回退**：在独占副本将 `mobility/Replace` 差分并入 `Assets/Campaign/Runtime` 同名文件，`hero`、`summon` 的新 Runtime 差分并入 `Features` 对应目录，新增 `HeroMobilityArt.cs`、`mobility/Runtime/MobilityHud.cs`，资源取同版 `Resources/P4`。保留根 `BattleSimulation.BeginRoom → ResetBoss1()`、`UpdateEnemies → if (enemyAi) StepBoss1(deltaMs)` 各一次及 `Features/boss1/GateBellFight.cs`。候选已有两处调用，不要重复添加。合入后在副本工程根目录对补丁绝对路径执行 `git apply --check <补丁>`、`git apply <补丁>`（参与文件 UTF-8 LF）。只改 `CampaignControls` 缓存按下方向且 Flush 清空、`CombatCommand` 传可选独立方向、`BattleSimulation.QueueMobility` 消费该方向。回退此修复用 `git apply -R --check <补丁>`、`git apply -R <补丁>`，反向检查已通过。回退整套用启用前副本及原 23 项改键备份；旧解析器不识别新增两项，不能把 25 项文件直接交给旧版。旧 M4 回放中强绑 Q 的夹具需显式交换或选空闲键。

**验证边界**：离线编译规则及实际 `TickSummon`、`OnApplicationFocus`、`Fence` 等处理片段，模拟物理键、焦点和父页门控，外设与声音为空实现。`off` 为旧试炼（C 原作护阵），新试炼以 90 级计划 §3 为准：C 跳、Z 随 Interact 改绑护阵。J07 父页须在失焦、改键浮层和切页时停止 `TickSummon`，清输入并等松键；战役修钟与护阵优先级留 J20+。未验证 Unity 全量编译、HUD/图集渲染、菜单可达、实机焦点与真人手感。token 用量或压缩阈值不可读取，无法精确判断 90%。
