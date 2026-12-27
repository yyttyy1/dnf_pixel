# G10 · 双钟远征入场构筑 · 2026-12-26 上海

**J26 + 固定角色席 E2 + J29 + G10 隔离联编通过。** 1,111 项基础检查、649 项二次锁检查，18 份同版合成实结档共 54 次重新锁定；15 对同档互换房主共 30 房，72 次开局、30 败、42 胜返镇、24 次短断重连。J30 可取本包接线。单人、剑剑、剑召、召召均按角色席索引，房主可在任一席。

## J30 接线

1. 在 `.agents/tmp/p4-j30/` 隔离目录按 [E2](../../prep/P19/SeatCheck/progress.md) 保留 P13–19 目录，取 J26 基线，先贴一次 `Seats.patch`，再按 [J29](../J29/progress.md) 贴 `P19.patch` 并加入 `P15/Runtime/ExpeditionSettlement.cs`。J28 若已取固定席，不二次换席；`P13/TrialHooks.patch` 正式以 J27 为准。
2. 在 `D:/dnf` 运行 `python -B -X utf8 .agents/plans/p4/next/G10/apply.py <隔离目录中P13至P19的父目录>`。脚本核输入，依次套 [P16.patch](P16.patch)、[P19.patch](P19.patch)，将 [RaidBuildGate.cs](Runtime/RaidBuildGate.cs) 加到 `P16/Runtime/`、[GuestBuildGate.cs](Runtime/GuestBuildGate.cs) 加到 `P19/Runtime/`，并核[六项输出](evidence/runtime.sha256)，再由 J44 贴后续差分。已在 `dry-l4vm4i8d` 验证首次应用和拒绝重复。只将 Runtime 纳入战役程序集；`Checks.patch` 针对 E2 `Driver.patch`，不与 J29 验证补丁叠贴。实装路径和 `.meta` 由 J30 管。
3. 每端以本角色 `RaidBuildLock.Pack(local.Profile)` 生成握手串，版本、房间、玩家和固定席来自 J28；姓名只展示。房主用未投影目录构造大厅锁，`TryEnterWire` 逐席检查 Lv50、`clear:C4-04`、`c4_c04_boss`、`c4_q05_close`，重建职业、已学与装配技能、三预设、实例、部位、强化、印片和图样许可，不收外部面板。北门或重试双方确认后 `TryFreeze(id, 2, host.LocalSeat, local, out candidate, out roster, out reason)` 从原始两串重新检查，比对指纹，核房主当前构筑、绑定本端服务并封存。单人使用 1、席 0。组队中 `roster[0/1]` 直接供战斗，不按谁开房调整。失败不启动，无半锁；原件和存档协议不变。
4. 客机每房构造 `new GuestBuildGate(guestLink, rules, sharedCatalog, originalBuild)`。北门与重试在当前本席快照调用 `gate.Send(view, command, localService)`，普通命令和房主命令沿用 `view.Send`。发送前重打包比对，持 `ActiveAdventures` 后才发 64 位十六进制摘要；未入队即时释放。构筑变动应恢复原配置或重入大厅。房主核当前地图票、发令席与原摘要，拒绝缺失或错误摘要。摘要用于一致性核验，不证明对端本地历史。
5. 客机每次 `SnapshotReceived` 用 `ExpeditionView.FromGuest` 取得已接纳的当前快照，先 `gate.Sync(view, localService)` 再开放操作或领取，失败关闭本房并释放。相同 Epoch 的等待快照保留锁；首个 Battle 快照接管原锁，不先释放也不加第二次。取消、离圈、无进展超时由 J44 清双方确认/投票并升 Epoch，非 Battle 新票释放等待锁。短断保留原锁和战斗；恢复时续原席、原局、原构筑。胜局账本写妥或败退离开 Battle 时双方各释放本端锁，J29 领取前须为 0。永久超时、关房和销毁调用 `gate.Dispose()` 或房主 `session.Dispose()`。均在游戏线程执行，局内禁止换装、预设、精炼和技能编辑。

## 证据与复跑

- [52 组投影](evidence/panels.csv)、[90 个拒绝样本](evidence/reject.csv)、[双职三套实按](evidence/actions.csv) 与 P16 的 J25 历史结果逐字节一致。本次输入独立来自 [J26 Growth](../J26/Growth/progress.md) 的实结合成档及受控夹具。单双人均对照原 `TrialRoom.Enter`，HP/MP 100/100、攻击倍率 1、减伤 0。强化和逐风 −15 HP 归一；A 冷却 ×0.7，命中返 1,000 ms、承伤 +20%，34 点脉冲后 59.2 HP；B 精挡/精拦后破势 40、截令 46；C 高低血回蓝 22/14。召唤三宠命中只计一次合击，每套 32 条信号重送无重复收益。非法技能、错职、错版、重复槽、未持有装备和未授权图样均在占席前拒绝。
- [54 次开门重建](evidence/locks.csv)：普通/桥/钟 × A/B/C × 两职各测单人 0、混编 0、混编 1，初次与再次锁定指纹、实例、技能及面板一致。实结档双反面和其他部件另计，如 A 承伤 +30%、返 1,200 ms。实结档 `||` 为原有三空槽；装配和重复槽拒绝另有带技能夹具。核错房、错席、错人数、重复本地绑定、取消、旧局和释放。原 18 档及本地只读副本字节一致。
- [30 房矩阵](evidence/matrix.csv)、[2,484 行事件](evidence/trace.csv) 与 [验证驱动差分](Checks.patch)：本机 127.0.0.1 TCP，三配对、常规/120 ms/抖动/短断/连续返镇，每对保留同档换房主。各房客机先确认、房主取消释放；房主握手后换预设则开局失败并解锁；每次开门和重试均测客机换装拒发、缺摘要与错摘要拒收、排队后不能换装，战中双端各 1，返镇归 0。首胜各角色只领一次。P17 原版验证票切换；J44 新增 15 秒等待截止、J27/J28 正式差分整合、实际界面及实体双机另验。
- `python -B -X utf8 .agents/plans/p4/next/G10/check.py`。仅在 `.agents/tmp/p4-g10/run-*` 生成构建和合成档。正式 `run-rz23urp_`，J26 五目录 2,165 项前后匹配 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。Windows64 C# 9 离线 208 源、.NET 8 回环驱动 214 源，另编 219 源入场检查；仅旧 M4Game 三条 CS0169。未启动 Unity 或 Player。局号、网络序号随运行变化。
- [248 项输入](evidence/inputs.sha256) `cb9f81464057c616a664e9f140f040e56613947b1c00c5416aa5b248785c79e6`；[12 项运行清单](evidence/run.sha256) `55ac5e26db7bb5d4628b576459e946e5fa213c1dda3751529807e5e6cd3675cd`；[22 项包清单](evidence.sha256) `6599c29c91f5c57465cd5226cfbc1812be514b39d54772d5802a5cc7886bddc5`。

回退：丢弃隔离接线副本，按 J26 → E2 → J29 重建；不套本包和依赖它的后续差分。没有档案迁移。`D:/dnf master@0ae590c`，仅写 G10 与独占临时目录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；本阶段交接限本包。
