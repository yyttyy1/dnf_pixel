# 单人试炼入口｜v3 档案与原试炼联编通过

2026-12-25，`D:/dnf`，`master`。改动仅在 `.agents/plans/m4/trial-gate/`。正式工程、用户档、其他包、Git 索引均未改动。未接入 Unity、联机或正式入口。按详细计划 §6 验证隔离候选，**未完成真人通关或可持久化的单人结局**。

从工程根目录运行 `python -B .agents/plans/m4/trial-gate/verify.py`，已实跑退出 0。需要 Python 3.10+、Git、Node、PowerShell 7.1+。导表、联编、档案与失败注入使用本目录内自动清理的 `run-*` 私有树，未读取本机玩家档。

## 接入

1. 在 `.agents/plans/m4/<调用包>/run-*` 空目录依次执行 `runpy.run_path(str(m4 / package / 'assemble.py'))['install'](tree)`，`package` 为 `profile-join` → `battle-join` → `trial-gate`。最后一步原样引入 `solo-trial/SoloTrial.cs`、`TrialPlayer.cs`、`Trial.csv`、`Cue.csv`，追加 `TrialGate.cs`；只在副本的 `ChapterRoute` 暴露一个内部只读服务引用，防止用甲档的进度启动乙档的构筑。`profile-join` 的路线锁负责 Trial 进入与释放。测试才另调 `trial-gate/assemble.py` 的 `install_tests(tree)`，从 `TrialChecks.cs` 提取原指令序列，产物 `Tests/TrialInputs.cs` 不进入运行时。
2. `RegionalClaims.Open` 创建绑定当前 `ProgressionService` 的 `ChapterRoute`；用 `Planning/Trial.csv`、`Planning/Cue.csv` 构造 `new M4.SoloTrial.TrialGate(service, route, service.Catalog.Config, rules, cues)`。从 Town/Map 调 `gate.Enter(seed)`，无需先调 `route.Enter`。权益与实战分开：只从 `world.worldFlags` 提取 `clear:`；原房间核验 Lv90、`clear:C4-04`、`claimedRewards` 中的 `c4_c04_boss` 与 `c4_q05_close`。路线另验主线前缀、互斥选择和待结算。无隐藏、评分、指定装备或满槽门槛。
3. 档案结构和目录校验后，用 `CombatBuildFactory` 对当前档副本构筑；`PresetId`、`EquippedItem(slot)`、`EquippedSkills` 和 `Build` 供只读查看。12 槽使用实例 ID，不从预设名推导物品或套装。同步数值和判定均由 `TrialRoom` 处理。按固定 120 Hz 调 `Tick(CombatCommand)`，`TryDrain(out string signal)` 读取事件；失败后 `Retry()`，离场 `ReturnToTown()`。在离场前读取单次 `<tick>:Victory:ENDGAME_TRIAL`，回镇会清空事件。

## 已验证与待审

`TrialGateTests.cs` 通过 `LegacyBridge.Prepare` 开第三套预设，**合成此前 C1–C4 权益、实战标记及背包实例**。未在本包打四章或实际制作装备。末任务由 `RegionalClaims` 真实提交；独占 `.tmp` 制造写失败，主档原样、回镇仍不得进；重试成功、v3 重新读档后，稀疏装备和空技能栏可进。反例覆盖新档、89 级、错误职业、任缺一条战胜或权益证据、错集合、上章断档、分支双选、悬空/重复/错位装备、丢失预设和跨档服务混用。

三模板经 `Equip` 将实例装入 A/B/C，重开读取。肩甲阶 2、武器 +1、F/G/H 为招架／刃风／旋风；未装天落仍为已学。固定 seed `20261224`，三套各在第 360 tick 无操作失败，再用原脚本指令重试；回镇重进的事件序列逐条相同。

| 模板 / 预设 | 脚本胜利 tick | 余 HP |
|---|---:|---:|
| chase / build_a | 1953 | 59.2 |
| guard / build_b | 1951 | 100 |
| flow / build_c | 2111 | 66 |

还验过战中装配、卸下和切预设被锁；中途放弃、旧会话失效、回镇换技能再进、重复胜利信号防重；试炼前后内存档编码、主档及 `.bak` 内容不变。以上是脚本回放，不证明手感、三种流派不可替代或 M4 退出。

`ExtraSkills` 与胜利时 `Ending` 明确标 `TrialDecision.PendingReview`。F/G/H 保留快照，尚未定义试炼中的多段、空中或招架判定，输入只传原四动作、移动与跳跃；没有已批准的套装判定，传空资格。胜利只出内存事件，无结局字段、发奖、写盘或可启用的结算开关。需另审终局交付与失败恢复方案后才可持久化。

token 用量或压缩阈值不可读取，无法精确判断 90%；依独占目录限制只在本包记录，项目交接由主会话统一汇总。
