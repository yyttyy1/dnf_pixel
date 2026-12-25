# C2–C4 章节路线候选｜2026-12-25

本目录是隔离候选。`chapter-route.patch` 只新增 `Assets/Scripts/World/ChapterGraph.cs` 与 `ChapterRoute.cs` 两个同名源文件，未应用到工程。依赖 `../c1-room/` 的 `BattleSimulation.EncounterId`、单房 `RoomCleared.Detail=nodeId`、`RetryRoom`，以及 `../level-cap/` 90 级档案支持。未改其它工作组、正式源码、配置、存档或 Git 索引。

工程根目录复验：

```powershell
python -B .agents/plans/m4/chapter-route/verify.py
git apply --check --whitespace=error .agents/plans/m4/chapter-route/chapter-route.patch
```

两条退出码均为 0。脚本复用 `level-cap/verify.py` 的镜像和 `c1-room/prepare.py` 的单房接入，只在本目录临时树执行导表、PowerShell 7 内存编译和测试，测试完自动清理。测试读取两张台账中的 `RewardId,Trigger`，不读经验数额，不重算等级或配装。

## 接口与边界

- `ChapterGraph` 构造传入 `regions/regions.csv`、`regions/nodes.csv` 及 `chapter-encounters/chapter1-experience-ledger.csv` 和 `regions/experience-ledger.csv` 的合并投影，列见 `run.ps1`。`Read(GameProfile)` 按 `EntryId / Next / Side / RequiredLevel / ExitLevel` 遍历已提交的前缀。`ChapterRoute.Options` 从当前 `WorldService.Profile` 重新计算主线、可补做事件、可见变化和锁定原因。不会改写 `questStage`、旧选择或未知标记。
- 首章需实战 `world.worldFlags: clear:C1-04` 和 `claimedRewards: c1_c04_boss, c1_q05_chapter_close`。每场依次确认真实通关及对应权益、交付权益；只有前者时重进直接交付。02 交付后开放 A/B，机关使用权由前置已交、共享权益未领推导，不扣背包。结算方同次写共享权益与唯一 `world.worldFlags: choice:Cn-A` 或 `choice:Cn-B`；半笔或双选锁定。C2、C4 隐藏在 03 交付后，C3-H1 在 04 交付后；可回镇补做。试炼出口需 C4-04 真实通关和首领权益、`c4_q05_close` 与 Lv.90，`Enter("ENDGAME_TRIAL")` 仅移交入口。无技能、装备、隐藏要求。
- `Enter(nodeId)` 调已注入工厂 `(nodeId, branchId) => BattleSimulation`。前两房分支为空字符串，精英和首领提供完整 `Cn-A/B`。C2 工厂可转 `StartMineEncounter`，C3/C4 按各包入口处理；工厂必须返回已经启动的指定单房。`Tick(command, observe)` 驱动当前实例并转发事件，清场后屏蔽继续连击的输入，待动作结束后只接受本房真实 `RoomCleared`。战败 `RetryRoom()`；`ReturnToTown()` 放弃未通关的残局。`OnInteraction(nodeId, trigger)` 仅供宿主确认实际交付、机关或隐藏交互后调用，不接受伪造通关。
- `submit(ChapterIntent)` 是唯一结算出口。`Route` 为选路前地区 ID 或选路后完整分支 ID，另含 `NodeId, Trigger, RequestId` 及仅实战存在的 `Victory`；不允许客户端提交 RewardId、XP 或物品。与首章入口约定一致，C2–C4 仍需宿主补接对应结算：在克隆档重新验证事件和资格，再按台账原子写实战标记、选择、权益、物品和解锁，成功后再返回 `ProgressionResult`。原首章 `ClaimChapter` 不能直接发放后续章奖励。`InventoryFull / SaveFailed` 保留原请求和证据，回镇后 `RetrySettlement()` 可续办。仅本次会话保留未提交请求，退出重载时从已写入事实恢复。

## 实测结果

- 反转输入行序，8 组 A/B 均到 `ENDGAME_TRIAL`，每组 12 个单房胜利、30 个唯一意图（共 96、240）。1 组当场完成隐藏并返回原进度，7 组无隐藏先到出口，再回镇逆序补做。错误地将 C3-H1 提前到 C3-03 的配置被拒绝。
- 实际战败后仅重置当前房，实测恢复 HP/MP 和普攻冷却。首次测试在敌人死后持续普攻时阻塞，原战斗核心等 `Action.None` 才结房；候选适配层在无存活目标时只传空输入，保留自然收招和真实通关事件。改后全部 96 场都用死亡后继续按普攻复验通过。
- 模拟满包回镇、真实独占 `.tmp` 制造三个机关写失败，均未改主档；重试使用相同意图。交付前读档、选路后读档、双选冲突、未知 `worldFlags / claimedRewards / teleports / questStage` 保留、9 级及 10 级入口、满级缺章末交付、89 级已交付等检查均通过。
- 测试以首章已完成档为起点，首战后直接设为 90 级压测越级绕门。借用首章巡山偶作为所有单房的对手，真实运行 `BattleSimulation`；测试替身只提交收据事实。未验证各区新敌人、正式 C2–C4 结算、Unity、世界交互实物、真人手感或试炼战斗。

token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接由主会话统一归档。
