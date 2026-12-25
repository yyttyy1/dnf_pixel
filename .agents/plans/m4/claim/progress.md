# M4 首章奖励领取样机（2026-12-25）

已完成隔离 C# 规则与验证，未接入正式场景、配置或共享源码。工程根目录运行：

```powershell
pwsh -NoProfile -File .agents/plans/m4/claim/Run-ClaimTests.ps1
```

默认用 PowerShell 7 的 `Add-Type` 在内存编译现行 `Combat/Progression/World` 源码和本目录的样机。加载正式 `Assets/Data/CombatConfig.json` 后，仅在测试进程内套用 `../progression/CharacterProgression.draft.csv` 的前十级门槛与解锁；`M3TestAdapter.cs` 模拟 Lv.10 保留余量。脚本接受 `-PatchedRoot <含 Assets 的等级补丁测试副本>`，此时排除适配器，直接编译副本并调用 `internal int ProgressionService.AddExperience(GameProfile, int)`。每次只在本目录的唯一 `claim-test-<GUID>/` 创建隔离档，由 `finally` 清理。未访问玩家档、Editor 档。

等级补丁联调由集成任务执行。已有保留副本时只需第二条，路径替换为第一条成功后 `Isolated tree:` 输出的实际目录：

```powershell
python .agents/plans/m4/level-cap/verify.py --keep
pwsh -NoProfile -File .agents/plans/m4/claim/Run-ClaimTests.ps1 -PatchedRoot '.agents/plans/m4/level-cap/run-实际目录名'
```

## 接口与结算

- `ChapterClaims.cs` 消费 `../chapter-encounters/chapter1-experience-ledger.csv` 和 `chapter1-route-rewards.csv`。`Claim(route, trigger, requestId)` 接受委托；`OnCombat(route, nodeId, signal, requestId)` 只接受节点通关或 C1-04 的 `WallStunned` 且 `Detail=gate_wall_charge`。调用者应传入当前战斗确认的节点和路线。`ClaimTests.cs` 提供固定物品夹具，不是 M4 正式掉落池。
- `GameProfile.claimedRewards` 直接存台账 `RewardId`，与旧 `floor:n` 分离。`processedRequestIds` 仅保留最近 128 条；改请求号、重进和缓存淘汰后仍按奖励键判重。重复请求返回 `DuplicateRequest`，权益全领返回 `AlreadyClaimed`，均不写盘。`InventoryFull` / `SaveFailed` 时允许同请求重试。
- 前两步 60 + 90 为三线共同起点，实战给 `bell_cord`，桥钟通过现有 `WorldService.Repair` 消耗并锁定。`claim:route_survey` 只对已开通的桥或钟生效，逐键补未领的 120 / 150 / 190 / 230，最多 690；不发额外包、不记通关、不发掉落。出发 340 单独确认。`world.worldFlags` 的 `clear:C1-xx` 只记录真实首次通关，与首次物品同事务；回头补打未打过的节点，可领掉落但不会重复领取 XP。
- 复用 `ProgressionService.TryCommitAtomic`，在同一克隆档中提交物品、XP、解锁、经验键、请求号及真实出现的世界变化，经 `ProfileStorage` 临时文件校验与替换后更新内存。救援事件、全街点灯和独立 80 同次提交，之后战败不撤回。首领首次通关与路线状态同次提交。不要再并发调用旧 `GrantRoomClear` 或单独第二次写世界状态。

## 实测（上面的默认命令，退出码 0）

| 场景 | 结果 |
|---|---|
| 标准、修桥、修钟各有/无救援，共 6 条 | 出发 1180，首领 1460，结章 1880；救援另加 80。重新载入 Lv.10+0/500 或 +80/500，真实通关数分别 4/2/2。 |
| 两条捷径各穷举四键的 16 个已领子集 | 32 个全过，连非连续子集也只补缺键，世界、背包、材料与通关计数不变。 |
| 先领 120 再修桥 | 勘察仅补 570；真实补打 C1-03 后首次物品一次、XP 为零。复打首领跨线去重。未修通或走错捷径均拒绝。 |
| 勘察、救援、首领写盘失败 | 独占真实隔离档 `.tmp` 制造失败；内存和主档不变。重载、原请求重试后仅入账一次，`.bak` 与旧档一致。 |
| 满包、并发、请求过期 | 满包可领纯 XP，混合奖励整笔拒绝，腾一格后原号重试。对同一进度服务并发两个勘察请求仅一笔成功，旧号离开 128 条窗口后仍不能重领。 |

正式接入仍需主会话处理章节图与战斗事件来源、老档 `floor:n` 和旧世界事件迁移差额、正式掉落池、统一成长服务及可复用的世界状态变更函数。样机使用真实档案服务和构造的事件，未运行 Unity 或完整战斗回放，未验证跨进程并发。仅改本目录，未提交 Git。

token 用量或压缩阈值不可读取，无法精确判断 90%；本阶段结果由主会话统一交接。
