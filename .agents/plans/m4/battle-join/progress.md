# M4 四章战斗合编候选 · 2026-12-25

`D:/dnf`，`master` / `ffbfc53`，按版本详细计划 §6。已在 `battle-join/` 的隔离副本跑通 16 个真实战斗节点、12 敌、18 招。首章标准/修桥/修钟及后续三章的 A/B 路线共 24 组单房场景，均完成战败、同房重试和固定输入复播。未改正式工程、其他包或玩家档，未提交 Git。自动审批以策略为由拒绝递归清理本包 `run-dev/` 和 `run-test/` 两个调试副本，保留在本地 `.gitignore` 范围内，复建不依赖它们。token 用量或压缩阈值不可读取，无法精确判断 90%；本包进度供主会话归档。

## 复建与调用

工程根目录执行，依赖 Python 3.10+、Git、Node、PowerShell 7.1+。`verify.py` 自动在本包新建并清理独立 `run-*`。测试基础树采用 `skill-combined/verify.py` 的输入及源码补丁顺序：`data-bridge/candidate` 的 Config、Planning、Tools 和正式 C# 副本 → `level-cap` → `skill-unlock` → `skill-loadout` → `skill-runtime` → `skill-combined/entry.patch`。仅采用 C# 差分，保留统一成长表、装备表和技能表。

```powershell
python -B .agents/plans/m4/battle-join/verify.py
```

下游在自己的 `.agents/plans/m4/<调用方>/run-*` 空目录执行以下组合；两个 install 各调用一次，节点路由、导表和档案组的 `lock_route(tree)` 已包含在内。也可在已准备好的 profile 副本上直接 `python -B .agents/plans/m4/battle-join/assemble.py <副本绝对路径>`。本组已实测 profile-join → battle-join 组装及导表成功，档案/试炼全流程归各自包。

```python
from pathlib import Path
import runpy
m4 = Path('.agents/plans/m4').resolve()
for name in ('profile-join', 'battle-join'):
    runpy.run_path(str(m4 / name / 'assemble.py'))['install'](tree)
```

- `assemble.py` 先叠 `enemy-turns/enemy-turns.patch`、`combat-input/combat-input.patch`，再装 `c1-room/prepare.py`、`chapter-route` 及 `combat-input/chapter-route.patch`；引入三章真实战斗 partial、敌人与房间增量、`RiftRule.csv`，最后按 `battle.patch` 合并。差分的基线是 `assemble.base(tree)` 的输出，不能单独对工程根应用。不再叠 C3/C4 各自的追斩补丁、末敌连击兜底或重复清事件；`AdventureSession` 的重试清事件由原有 entry/settlement 两条互斥路径各负责一次。
- `Tools/regional.mjs` 读统一节点和预算，`Config/ChapterRoom.csv` 保留 C1，后 12 房由 `RegionalRoom.csv` 提供站位，`Planning/Node.csv` 提供敌人次序；C3 用 `(nodeId,instanceId)` 取对应主招、首次延迟和耗蓝。导出器由阻止规划敌人与实战同名改为必须存在实战定义，检查实例、出生边界、血量、预警/恢复时长、矿车距离和深庭墙/招序。直接生成 Unity JSON 与原型两份输出，无二次拼改 JSON。后续区域使用 `ChapterGraph`，未新增 M3 `worldAreas` 或世界地图。
- `ChapterBattle.Start(service,nodeId,branchId)` 仅用于规则工厂，按当次角色构筑和技能槽生成真实 AI 战斗。`ChapterRoute` 传 `(node, fork) => ChapterBattle.Start(service, node, fork)`。C1 与 C2–4 的 01/02 传空；C2–4 的 03/04 传完整 `Cn-A` 或 `Cn-B`，错误分支与非战斗节点入场前拒绝，重试不重读角色。`EncounterBranch` 同时在工厂返回、递交胜利时核对。C2-03 改初始纵深；C3-03/04 改干岸；C4-03 改首墙缺口。C2/C4 首领保留路线身份，两路使用相同首领规则。首章权限和敲钟次数由上层世界管理。
- `RoomCleared.Detail=nodeId` 是单房结算凭据，`ChapterRoute` 收到时就停止驱动该实例并交付一次；只在独立战斗继续推进 850ms 后发 `Victory`，不自动切换下一房。`ChapterGate.cs`、`ChapterGraph.cs`、`ChapterRoute.cs` 和 `ChapterBattle.cs` 属战斗组安装；`ChapterRoomAdapter.cs`、档案、奖励及战斗锁由 profile-join 提供。试炼组在两者之后接入。

## 实测证据与边界

- `runs.csv` 记录 24 行场景、等级、输入 SHA256、tick、剩余 HP/MP 和事件总数。C1 按 Lv1/3/5/8，C2–4 按各节点 `RequiredLevel`，独立新角色仅补至对应基础等级，未加装备、改敌人或强制胜利。`BattlePilot.cs` 只加入测试编译：首次以确定性策略录制指令，固定输入 SHA256 和结果与表逐行比对；同房实际战败不排空事件，重试再原样输入，逐 tick 事件和终局坐标、HP、MP、时间一致。每次清房和胜利各一次，钟路另在首次预警敲钟。**C2-03 上道岔 Lv23 余 13/335 HP**，下道岔余 105/335；这是单条输入的风险提示，不能据此认定平衡达标。
- 18 组后续章场景分别给出准入所需的已完成前缀，实际调用 `ChapterGraph`、`ChapterRoute.Enter/Tick` 复播，核对正确分支、唯一实战通关凭据、失败后回镇仍保留同一提交。接收器固定返回 `SaveFailed`，不结算 XP、物品或档案。C1 三路线仅验证入口清单与战斗，未在本组触发真实世界修复。
- 同一次 C# 编译通过项目 `CombatCoreTests`、`EnemyTurnsTests`、`InputReplay`、`CombinedTests`、`MineTests`、`RiftChecks`、`CourtTests`。仅适配 C2、C4 专项调用点的统一分支入场签名；专项的边界测试沿用各组原有站位/属性夹具。已复核 C3 双岸耗蓝互换、C4 双缺口和两阶段招序；固定输入 C2 五战、C3/C4 首领全过。4 个错误表样本（重复实例、出生越界、错主招、首领 HP 漂移）均拒绝且三份已有导出字节不变。
- 本包没有验证正式 Unity、HUD/图像/真人手感、完整跨章成长和结算、存档升级、三构筑差异或试炼战斗。跨章固定输入和实物奖励由 `journey`、`profile-join` 负责。未将测试输入控制器接入运行时。
