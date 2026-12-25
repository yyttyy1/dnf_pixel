# M4 战斗输入修复 · 隔离差分已复验

`D:/dnf`，`master @ ffbfc53`，仅写 `.agents/plans/m4/combat-input/`。未修改正式源码、表格、用户档、Unity 或其他组的文件，未提交。交付给战斗汇合组和 U2。

从工程根执行 `python -B .agents/plans/m4/combat-input/verify.py`，需要 Python 3.10+、Git、Node、pwsh 7.1+。加 `--record` 在全部通过后更新 `report.txt`。脚本仅在本目录 `run-*` 副本内导表、编译、写测试档，结束清理。`original` 必须复现指定失败且保留正常对照；`fixed` 与 `stack` 必须全部通过。`REPRO FAIL` 只应出现在 `original`。

## 接入顺序

- `combat-input.base.patch` 作用于原始工程脚本副本。`combat-input.patch` 是**二选一**的 M4 版，作用于 `level-cap` → `skill-unlock` → `skill-loadout`（含 `SkillLoadout.cs`）→ `skill-runtime` → `skill-combined/entry.patch` 之后的脚本副本。两版都只改 `Assets/Scripts/Combat/{BattleSimulation,SkillTimeline}.cs`，LF 差分；测试脚本用 `git apply --whitespace=error --include=Assets/Scripts/**`。
- `c1-room/prepare.py` 安装章节房，`chapter-route/chapter-route.patch` 安装路线脚本后，叠**本目录** `chapter-route.patch`，让 `ChapterRoute.Tick` 直接透传 `command`，删除原路线层空输入兜底。组合时跳过 `combat-c3/check.py` 的两处 `Mp >= 20` 替换和 `combat-c4/verify.py` 的追斩、清场局部替换，保留章节其他机制。本包未执行 C2–C4 真实敌人汇合；交战斗汇合组主验。
- `BattleSimulation.CanChase` 是新增公开只读属性。HUD 可直接按可接追斩高亮：角色处于战斗且存活、未受击或跳跃、普攻中或空闲、命中窗口未过、场上还有敌人、追斩可用且 MP 足够。耗蓝来自原 `SkillDefinition.mp`，经 `SkillTimeline.MpCost` 内部只读属性读取；不更改 `CombatCommand`、事件与数值表。

## 修复与实测

`Tick` 在无活敌时跳过输入、缓冲消费及走位，照常推进顿帧、收招、敌人更新和原 `CheckRoom()`。不会提前强行取消动作或新造通关事件。空闲和普攻中的追斩合并到同一入口，只有足蓝且时间线启动成功才取消普攻、扣配置 MP、清追斩窗口；失败走原有其他输入优先级，短按仍按原时限到期。

| 120 Hz 行为回放 | 原版 | 两种差分 |
| --- | --- | --- |
| 走到末房首领身前，持续 X 穿过两阶段，倒地后继续按 | tick 1308 死，之后多起手 12 次，观察期无清场或胜利 | 死亡 tick 不变，1349 清场、1452 胜利各一次，与松键及死后全按对照一致 |
| 致命普攻前短按 A，此后空输入 | 仍放追斩，MP 100→80 | 仅普攻，无额外扣蓝 |
| 普攻中、收招后窗口分别用 0 / 19 / 20 MP 接 A | 0、19 都能放，20 正常 | 0、19 保持原动作与 MP、无冷却；20 恰扣至 0，只起手一次 |
| 仅内存中改蓝耗至 27 | 26 能放，31 剩 11 | 26 拒绝，31 剩 4 |
| 追斩 CD 内再命中，按 A 对照不按键 | 第 1 tick 就丢失普攻 | 60 tick 的动作、段名、进度、位置、MP、两项冷却和事件数一致 |
| CD 中 A+D、低蓝 A+X | 吞掉防守、错误追斩 | 分别防守、普攻 |

`InputReplay.cs` 用公开指令走位、攻击与重试，不改敌人状态，不伪造掉血或通关。边界回放以测试构筑 `maxMp` 固定命中回蓝后的实际 MP，关闭敌人 AI 隔离出招时序；另跑开 AI 战败重试、真实 AI 技能组合与路线测试。已验证 A 缓冲提前过期、命中前短按只衔接一次、窗口关闭、两敌倒一仍连击、重试清理缓冲/事件/冷却。原 `CombatCoreTests`、`InputMappingTests` 通过。

`stack` 从 `data-bridge/candidate` 导出 90 级及 8 技能，直接跑 `C1-01` 普攻→追斩→普攻→冷却追斩与双槽齐按，旋风双击，再按 X+A+刃风，真实 `RoomCleared.Detail=C1-01` 与 `Victory` 各一次，重试通过。原 `CombinedTests` 的 4 技能、受击中断与存档重载通过。原 `ChapterRouteTests` 删除兜底后 8 路 × 12 场通过，使用首章巡山偶替身与测试结算，不能等同于后三章真实难度、正式接入或 Unity 人工验证。

本包阶段交接：上面三份差分和 `verify.py`、`run.ps1`、`InputReplay.cs`、`report.txt` 均在本目录。token 用量或压缩阈值不可读取，无法精确判断 90%。
