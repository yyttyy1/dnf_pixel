# M4 §6 终局记录与失败恢复｜隔离候选通过，待裁决

2026-12-25，`D:/dnf`，`master` / `ffbfc53`。只写 `.agents/plans/m4/ending-record/`。**可在同一单人会话、顺序处理输入和保存的前提下纳入隔离联验；尚不应正式启用。** 原 `trial-gate`、`journey`、正式源码和用户档均未改。没有提交、联网、Unity 或真人验收。`Ending` 仍为 `TrialDecision.PendingReview`，不代表结局内容或 M4 退出已获批准。

## 提案与边界

- 只在 v3 的 `world.worldFlags` 追加一次 `ending:ENDGAME_TRIAL`。旧档缺此标记即未记录，不从 90 级、四章权益、章节战胜或已交任务补推。不使用 `clear:`，避免混入章节首胜、配方等判定。不改存档版本、字段、请求历史、经验、奖励、解锁、遭遇计数、剧情或试炼重玩资格。
- `assemble.py` 仅修改调用方私有 `run-*` 副本中的 `TrialGate.cs` 并加入 `TrialEnding.cs`。进场绑定原 `ProgressionService`、档案对象和未过滤技能的编码快照；`Active` 核对路线与本次实际 `ChapterStep`。只有本房 `TryDrain` 读到精确的 `<当前 tick>:Victory:ENDGAME_TRIAL`、`Cleared` 且 Boss HP 为 0 才产生一次内存 `PendingEndingId`。外部传入事件字符串、状态或其他请求号都不能产生凭据。
- 读取胜利事件后，**回镇之前**调用 `gate.TryRecordEnding(gate.PendingEndingId, out string message)`。在 `TryCommitAtomic` 的服务锁内再次比对本次试炼、请求号、进场档和已有标记。现有 v3 `ProfileStorage` 检查其他会话的写入；成功后清空请求，同档再赢仍可读胜利事件，但没有第二个待存号。持久幂等依据只有标记，请求号不写盘。
- 临时写失败时留在原胜利房，保留当前请求号再调用同一方法，**不是** `Retry()` 重打。若提示其他会话已改档，退出后重新读最新主档，检查标记；旧会话没有权限覆盖。若选择回镇（含宿主直接退路线）、换档、重开或进程退出，未提交的凭据失效；档内仍无标记时必须重新获胜。本提案没有跨进程待结算日志。`.bak` 是上一个有效主档，刚完成时它按设计还没有标记；若这时主档损坏而回退，需重新获胜。再有一次正常保存后，备份才包含已完成状态。
- 正式接入前请主会话裁决标记名称、是否接受上述离场与回退语义，以及宿主在回镇前处理保存反馈、保留失败重试或明确放弃的时点。原链路只读信号就回镇，不会自动写入。本包没有替宿主启用或设计终局剧情。

## 复验结果

从工程根目录运行，下述两条都已实跑退出 0。Python 3.10+、Git、Node、PowerShell 7.4+；导表、C# 联编、测试档和结果均在本包自动清理的 `run-*`，无玩家默认档路径。

1. `python -B .agents/plans/m4/ending-record/verify.py`：旧档使用 v0–v3 编码夹具；四章资格由测试合成，单人试炼由原 `TrialInputs("plain")` 真打。实测无凭据、未读胜利、中退、战败、旧胜利、绕过 gate 回镇、不同档同内容、同服务档案引用替换或内容变化均不能写。独占 `.tmp` 连续两次失败，内存对象、编码、主档及 `.bak` 均不变；解除后同号提交，主档与内存仅多一个标记，`.bak` 字节等于原主档且可校验。两服务同路径各自获胜，后提交的旧会话被拒；重读后重打无第二次写入。另验失败后离场重开要新胜利、后续正常存档后损坏主档可读回已完成备份，以及 v0–v3 无标记旧档读取不改盘。
2. `python -B .agents/plans/m4/ending-record/verify.py --journey`：调用 `journey/verify.py` 的 `assemble(tree)`，仅给副本插入胜利后提交和重读检查。三条路线各自从新档录制并重放，校验六份主备 v3 payload 仅相差标记。脚本总战斗 tick：`chase / AAA` 20120，`guard / BBB` 19207，`flow / ABA` 21555。未改 `journey/report.json`，不把脚本战斗时长当作人工旅程时长。

可选联编入口：在私有 `profile-join → battle-join → trial-gate` 树上额外调用 `runpy.run_path(str(m4 / 'ending-record/assemble.py'))['install'](tree)`；`trial-gate.install_tests(tree)` 和 `EndingTests.cs` 仅供测试。正式工程没有候选开关。

token 用量或压缩阈值不可读取，无法精确判断 90%；遵循独占目录限制，仅在此记录，由主会话汇总交接。
