# 首章唯一结算入口 · 2026-12-25

隔离联编通过。基线 `D:\dnf`、`master` / `ffbfc53`；本组只写 `.agents/plans/m4/settlement/`，没有改正式工程或其他组文件、提交 Git、启动 Unity 或使用玩家/Editor 档。真实 `BattleSimulation`、`AdventureSession`、磁盘存储和 `c1-room/` 节点通过；Unity 入口、HUD、正式混合房掉落表及真人体验未接入。

根目录复验（Git、Python 3.10+、Node、PowerShell 7.1+）：

```powershell
python -B .agents/plans/m4/settlement/verify.py
```

退出码 0。`verify.py` 用 `level-cap/verify.py:mirror` 在本目录全新 `run-*` 私有副本套用 `level-cap.patch`，复制 `claim/ChapterClaims.cs` 和 `integration/LegacyBridge.cs` 原件至副本 `Assets/Scripts/Progression/`，执行 `git apply --check --whitespace=error` 后套 `settlement.patch`（必须在上述准备之后），再以 `c1-room/prepare.py` 安装真实节点。副本中重新导表，`Run-Tests.ps1` 编译真实房间适配 `ChapterRoomAdapter.cs`、规则与测试，读 `chapter-encounters/` 两张 CSV，生成合成档；每轮临时目录结束自动清理。`--without-rooms` 仅在没有房间包时检验独立规则编译和旧回归，不跑章节测试。`.gitignore` 已排除本机打包目录 `stage/`，复验不读取它。手动合并时 `ChapterRoomAdapter.cs` 需随房间包一起加入规则程序集。

SHA-256 前 12 位：`settlement.patch` 7C6A2BAC70A8；`level-cap.patch` 97DDB335D03F；`ChapterClaims.cs` 0D5D2691DCAB；`LegacyBridge.cs` 6C35AD623437；`chapter1-experience-ledger.csv` 125D50F85F44；`chapter1-route-rewards.csv` 35F3031D69B1；`c1-room/prepare.py` 2F28B689CCF3。

## 原入口与差分

- M2 `M2AdventureGame.EnterLayer` → `AdventureSession.Enter`；M3 `M3TownGame.OpenRoute` 的标准入口和 `EnterLayer` 也走 `Enter`，两条捷径走 `EnterWorldRoute`。原 `Tick` 收到 `RoomCleared` 后 `ResolveRoomClear`、失败 `RetryReward` 都调用 `GrantRoomClear`，`FinishReward` 对非标准首领再调 `WorldService.CompleteRoute`；`WallStunned` 另调 `DiscoverHiddenEvent`。原楼层 `RoomCleared` 后还会自动进下一层，最后才 `Victory`。`LeaveDungeon` 会 `SaveNow`，两场景强退/快捷保存也会写，M3 抓图还有绕会话的 `capture-first-clear` / `capture-hidden`。这正是新旧双付、保存失败只有半份路线状态、旧会话退出覆盖的风险点。
- `AdventureSession.OpenChapter(ledger, routes, new ChapterRoomAdapter(), mixedItems, out message)` 必须在镇上显式调用。先验证台账，再复用 `LegacyBridge.Prepare`，在同一候选档提交原有迁移和 `world.worldFlags: chapter:C1:active`。失败保留原件，本次会话禁止退回旧发奖；成功后重开不重复写。已存在 `c1_` 权益的早期测试档也禁止退回旧发奖。**未切换且没有章节权益**的 M2/M3 档保留旧行为，旧入口回归仍可运行。补丁不会让旧版二进制自动认识 M4。
- 山门统一 `EnterChapter(route,nodeId,out message)`，`C1-01` 入口固定 `standard`。经过台账、实战标记、`ChapterGate` 检查，用 `StartEncounter` 实战，并从真实房间取 `EncounterId` 和区域，禁止拿旧层号当节点。`Tick` 只处理本场 `RoomCleared` 和首领 `gate_wall_charge` 的 `WallStunned`；普通节点置 `GateReached`，首领置 `Completed`，不再串入旧楼层 `Victory`/`GrantRoomClear`。钟路首领每战限敲一次。回镇委托只调 `ClaimChapter(route, trigger, requestId)`，拒绝战斗中交付、客户端自报通关和救援。重复挑战按奖励键和真实通关标记判定；实际打通另一条首领路线只提交该路线状态，不重复掉落或经验。
- `ChapterClaims` 内部同一次 `TryCommitAtomic` 处理装备/材料、XP、升级解锁、通关、世界变化和请求号。`C1-01/02/04` 复用现有 `ResolveDrops` 的权重、数量及种子，仅取物品行；XP 只读章节台账。`C1-03` 物品从外部注入，本次测试固定 `iron_ore`、`ash_wood`、`echo_charm` 各 1，仍待正式物品池。背包按全部装备数量检查，满包不扣不发。失败冻结本场信号和请求号，只有成功或持久键已领后才对表现层发出通关；可 `RetryReward`。显式离开会放弃未提交的信号，需重打，回镇本身不轮换 `.bak`。成功救援独立存盘，之后战败不撤回。
- `ProgressionService` 旧写入口与章节事务共用锁，`ProfileStorage` 为同路径写入加临时独占锁，服务实例检查已读主档是否变化，防旧会话 `SaveNow` 盖掉新进度。拒写未来版本主档/备份和已读双坏档；保留损坏原件 `.rejected-*`，无替换后清理导致的假失败。该保护依赖使用补丁后的 `ProgressionService` 和 `ProfileStorage`；没有测试两个真实 OS 进程、断电或旧二进制并行写档。

## 历史证据与联测

本地只读 `git show b716d4a:Config/DropTable.csv`、`git show 855361f:Config/DropTable.csv` 及两版 `ProgressionService.cs` 差异已核对：M2 与 M3 三层首通保证且仅一次付 60/90/120 XP，M3 新增 `bell_cord`，没有改原首通给付规则。`floor:1/2/3` 是 `GrantRoomClear` 同一事务写入的凭证，对应 C1-01/02/04，缺新权益才补 0/30/160；原 M3 的 `discoveredEvents` 有 `hidden.lamplighter` 且缺新奖励键才补 80。不能根据等级、物品、请求号、路线、后续通关猜首通，不能给 M2 无绳老档倒补绳、装备或未做过的委托。此类档可继续标准线。

| 场景 | 本次实测 |
|---|---|
| 导表与旧回归 | 90 级数值对照、`ProgressionM2Tests`、`WorldM3Tests`、`LevelCapTests` PASS。 |
| 实战 6 路 | `SettlementTests` 以固定 120 Hz 键盘指令驱动真实 AI 和会话，没有伪造奖励事件或改敌人。验证 C1-03 两类敌人、三条路线首领均为旧塔、钟路敲铃、每场回镇重载、复打不重付。首领前 1180，普通结章 1880，救援结章 1960，标准 4 场、桥/钟各 2 场，Lv.10 余 0/80。 |
| 历史 v0/v1/v2 | 故意用已有 270 XP、物品但无领取证据的 v0，仅修物品序号；真实再战才给 60。v1 模拟 M2 无绳三层，270 + 190；v2 三层且有救援，270 + 190 + 80；继续标准线分别到 1880/1960，无重发。升级时锁 `.tmp`，主档和内存无变化，解锁重试保留原版 `.bak`。 |
| 稀疏和重叠凭证 | v2 仅 `floor:1+3`，旧 180 只补 160，弱线索不给第二层或隐藏 XP；桥勘察补 690，结章 1880 后回头真打 C1-02/03 只发物品。旧新同键并存只恢复缺失通关标记，`floor:4`、`floor:01` 不误认。 |
| 失败重试 | 满包整笔拒绝，离开后旧请求无效，重战腾位后重试成功，满包仍可领纯 XP；勘察、救援、首领锁 `.tmp` 时无半份权益，解锁后只入账一次，成功救援后真实战败重练仍保留。 |
| 并发与坏档 | 同一服务两路勘察只有一笔、128 条请求淘汰仍不重发；同路径两个独立存档服务并发同场胜利只有一笔成功；旧快捷保存不能覆盖。模拟高版本主档/备份、双坏拒写；坏主档或坏备份均留原件。 |

汇合时由主会话协调 `save-v3` 的 `ProfileStorage.TryRead`、`capacity` 的装备容量检查、`replay/retry-fix` 的旧会话重试分支。本组仅对 v2 envelope 实测；v3 组另做联验。正式场景需提供台账加载、混合房物品来源、山门及公告栏按钮、未结算离开提示、`GateReached/Completed` 文案，M3 抓图要隔离测试档；不要在回镇、`Victory` 或 UI 再发奖。未进行正式项目改动、联机、发布或美术验收。

token 用量或压缩阈值不可读取，无法精确判断 90%；本组独占目录，统一交接由主会话负责。
