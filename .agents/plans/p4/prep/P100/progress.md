# P100 · J30 刃风真实输入与模拟移交对照 · 2026-12-26 上海

D:/dnf，master@0ae590c；交龙转 J36。全中时原招第 116 拍可接，P53 模拟第 57 拍可接，早 59 拍。**这是隔离对照，未改原招。** `DefaultOn=false`、`Authorized=false`，正式授权及掉落池均未写入。J35 未冻结，不能据此签出 J36。

复验：在根目录用 `python -B -X utf8 .agents/plans/p4/prep/P100/check.py --project .agents/tmp/p4-j30/Project --case release`。不带参数默认同源。依赖 Python 3.10+、.NET 8 SDK 和 G08 的托管引用。先锁父级 candidate.sha256（`ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`），J30 取用文件逐个核原字节，8 表及 Campaign.json 另对 P29；G08、P 包按 LF 锁摘要。只在 `.agents/tmp/p4-prep-p100/watch-*/` 新建副本，编译前不符即停；`--write` 仅更新本包证据。236 项 [inputs.sha256](inputs.sha256) 摘要 `758f6d66dc2071fef1b3e86363128d1f9a915911105b5edb54b07d6381cd9869`；[report.json](report.json) 摘要 `e1be8b8c37ddca22b6278c1f4a8428164dd0b0f0ffa4752d40d689659a55def1`。

[Check.cs](Check.cs) 用内存合成档，经 TrySetSkill、InputProfile、ActionInputBuffer、AdventureSession.BuildCommand 到原 BattleSimulation.Tick。夹具接管排空事件，跳过房间发奖。将命令、前后 Sample 及事件副本传给 [BladeObserver](Runtime/BladeObserver.cs) 的 Observe(Beat)。每实例观察一次实际 ActionStarted，拒绝重复起手。原 Hit 没有目标编号，用同源 SkillTimeline 定位回调、逐拍核原段和 CD，按目标 HP 差取有效伤害，浮点误差小于 0.001 HP。模拟只喂 P53 EchoBench，先推进再接真实 PlayerHurt。局号、席、角色、施放序号用 CastId，wave + 从 0 起事件 + 目标用 HitId。Accepted 和 mpChanges 是房内拍，其余窗口和事件拍从施放算第 1 拍；1 拍 25 Q，3 Q 为 1 ms。

实际 C# 9 联编、显式指定副本只读复跑均过，仅 M4Game 三条既有未用字段警告。21 组，旁路开关 2,344 拍逐拍状态与事件一致，32 次模拟快照恢复，41 次已结算票据重送无变化，67 次错席、伪造剩余事件及旧局快照被拒。五组原样本与 P53 对齐。F/G/H、改键、44 级、43 级拒绝、空槽、同拍普攻抢先及重复按键均覆盖。

| 输入 | J30 原招 | P53 模拟 |
|---|---|---|
| 全中，50 级空装 | 32/54/76 拍三击 480；25/25/45 ms 顿帧；431→371 MP；1 秒后余 CD 13095 ms | 同；第 27 拍移交，锁释放点与朝向 |
| 全空 | 第 105 拍可接；1 秒余 CD 13000 ms | 第 57 拍可接；CD 相同 |
| 第 56 拍纵移；另测第 48 或 57 拍按普攻 | 不移动，短按过期 | 第 56 拍走；两次独立试验均第 57 拍受理 |
| 第 57 拍反向 | 第三击空，288 | 锁向，480 |
| 抛石偶第 26/27/32 拍击中 | 0/0/132 | 0/480/480；第 27 拍已先移交；第 100 拍余 CD 比原招多 95 ms（第 27 拍受击组） |
| 双目标，次目标剩 150 HP | 5 次有效命中，630；只停 95 ms | 同 |
| 末敌仅 75 HP，第 57 拍按普攻 | 首击清空，后续零伤，不接招 | 理论自由 460 ms，房内无可用目标，旁路阻止接招 |

巡林人短刃、滑轮腕机组：原刃风 492，MP 只扣一次；原战斗第 116 拍起普攻，145 拍命中 371→383，147 拍追斩 383→363，180 拍余 CD 3571.667 ms（含 200 ms 退款）。模拟只量到普攻受理，未向实体派发装备收益。抛石偶仅预置预警进度和站位，落石、硬直、打断由原 AI 裁决；致死组单独将合成构筑 HP 降至 10。离房、重试在首击顿帧时关闭，倒地与清房自动关，重试换局号后原招三击，旧票无效。

接入及回退：只作普通房固定目标比较，事件不足或目标移动即停止，未验移动敌人、场景机关、脱手后新招实际并发结算、联网、双机、真人。J35 后先重新锁同版数据；J36 在 TryStartEquippedSkill / AdvancePlayer / ResolvePlayerHit / ReceiveEnemyHit / BeginRoom 按上表对照，重试或离房须先 Close 并换局号。模拟不作为正式判伤或授权，回退停用本包即可。未开 Unity / Player、外联、提交或修改上游。token 用量或压缩阈值不可读取，无法精确判断 90%；本文件兼独占区交接。
