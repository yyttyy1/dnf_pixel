# C2–C4 区域支付候选｜2026-12-25

已在 `D:/dnf/.agents/plans/m4/regional-claims/` 完成隔离验证。基线 `master` `ffbfc53`，未接入正式工程、玩家档、网络或 Unity，未提交。按版本详细计划 §6 交付规则层；真人通关和地区敌人强度仍待实测。

```powershell
python -B .agents/plans/m4/regional-claims/verify.py
python -B .agents/plans/m4/regional-claims/verify.py --quick
```

前者跑 64 条地区路线，后者跑一条；均使用临时目录、PowerShell 7 编译和实际文件存储。完整路径矩阵已通过；加入 v3 桥后用 `--quick` 跑首章回归、一条地区路线和工坊消费，退出码均为 0。旧开发副本 `run-dev/` 被忽略，脚本不读取它。自动审批拒绝递归清理该目录（`blocked by policy`），故保留。新运行目录随测试自动清理。

## 接入

- `verify.py` 的 `prepare` 在 `settlement/verify.py:stage`（等级上限、首章领奖、旧档桥）之上应用 `settlement.patch`、`workshop/schema.patch`、`c1-room/prepare.py`、`chapter-route.patch`，再套本包 `regional-claims.patch`。`workshop` 函数展示另一路 v3 接法：沿工坊已有槽位与容量合并点接上存档和工坊差分，最后追加本包 `v3-capacity.patch`，使首章混合房与区域奖励都看档内格数。本组差分应用前均先在私有副本 `git apply --check --whitespace=error`。
- `regional-claims.patch` 仅改 `Assets/Scripts/Progression/ChapterClaims.cs` 并新增 `RegionalClaims.cs`。同名独立文件供审阅，不重复复制。首章和后三章共用 `ChapterClaims.Pay` → `TryCommitAtomic`、一次性权益过滤、请求号去重、`AddExperience`、物品发放与存盘成功后回执。保留 C1 原有规则，包括勘察与实际首胜分开；不替换 C1 物品表。
- 宿主调用 `DnfPixel.Progression.RegionalClaims.Open(progression, regions, nodes, mergedLedger, startRoom)` 得到 `ChapterRoute`。输入是 `RegionLink[]`、`NodeLink[]`、首章及地区合并 `RewardRow[]`、指定单房工厂；投影见 `run.ps1`。读取 `data-bridge/candidate/Assets/Data/CombatConfig.json` 中 `firstClears`，逐条与 `equipment/FirstClear.csv` 比对；地区仅有固定首胜包，非零 `optionalPool` 拒绝。正式宿主还需装载规划表及提供房间工厂和交互回调。
- 只接收路线层内部产生的凭据。在事务克隆上重新执行 `ChapterGraph.Read`，核准当前节点、分支、触发器及 `RoomCleared.Detail`；交互不得携带战斗事件。按台账发放经验，`claimedRewards` 保留全档原键，`clear:Cn-xx` 与 `FirstClear.blueprints` 共同证明图纸，`choice:Cn-A/B` 与共享 q03 键同笔提交，隐藏事件另记 `world.discoveredEvents` 的节点 ID。客户端没有填金额、物品或首胜奖励键的接口。此处按单机宿主可信模块划界，未实现 M5 联机鉴权。

## 实测范围

- 复用首章 `SettlementTests`：标准、桥、钟各含有无隐藏，旧档、重复、并发、失败重试回归通过。以这些实际合成存档为起点，8 种 A/B × 8 种隐藏时机共 64 路；每路 12 战、30 个地区权益，合计 768 次 `BattleSimulation` 清场、1,920 笔地区收据。后三章用首章巡山偶替身，交互由宿主测试调用确认；未用实际地区敌人或地图。无隐藏也能满级，晚补隐藏经验不溢出，最终 76,433 XP、Lv.90、9 张图纸、轨铜 9 / 裂谷潮盐 6 / 月庭镜晶 9 和三种核心各 1。C3 隐藏延至首领交付后；缺章末交付或仅 89 级不能进试炼。只验入口。
- 第一次 C2-01 清场实测填满背包、模拟整理后独占 `.tmp` 触发实际写失败，内存与主档均不变。同一意图重试后仅入账 1,524 XP、护灯肩片一件、轨铜 2 和长裤图纸。错房、失败事件、无凭据、同号重放、换号及请求缓存失效后重放均未重复支付。分支另一侧旧意图被相同奖励键挡住。
- v3 兼容测试单独使用**合成**首战凭据，将迁移档装到 26 格，最后一格成功领取并重载为 27/27。另将无提前隐藏的完整通关档接入实际工坊，制作 7 张首胜配方和 1 张等级配方，原实例升阶两次，重载后 6 种地区资源均为 0。未实现实际背包转存入口。

token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接由主会话统一汇总。
