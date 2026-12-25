# 月痕深庭 · C4 私有候选的汇合点

从 `D:/dnf` 执行 `python .agents/plans/m4/combat-c4/verify.py`。Python 3.10+、Node 与 PowerShell 7.1+。`verify.py` 将正式 Combat、导表器、Config 和首章 `ChapterRoom.cs` 复制到本包临时目录；导表器打印的 Assets/prototype 路径位于该副本。测试后自动回收。仅 `CourtEncounter.cs` 是玩法候选；`CourtTests.cs` 的站位、MP 边界和输入记录仅供测试，勿编入游戏。

## 主会话接线

1. 两份 Enemy 增量沿用正式表头。合并 `front_guard`、`summon` 到 Kind；`arc`、`court_wall` 到 Shape。守晷人仍是 `boss`，按 `Definition.id` 分派行为。不得重排 `court_arc|court_drain|court_seal`。`ChapterRoom.delta.csv` 直接按 NodeId 关联 `regions/nodes.csv.Enemies`，按列顺序绑定实例；不重复定义敌人名单。副本校验区域表数值、出生边界、实例和行数；只拼出第四章战斗 DTO，不放开 C1 导表器的地区或全量校验。`roomIndex` 暂用 12–15，不作关卡键。
2. 复用 C1 的 `partial BattleSimulation`、`ChapterRoomDefinition` 和 `StartEncounter(string nodeId)`。单参委托给双参 `StartEncounter(string nodeId, string branch)`；找到非空房间后、修改 `encounter` 前调用 `SetCourtRoute`。C4-03 只认已确认的完整 `C4-A` 或 `C4-B`；入口条件仍由路线层验证。重试保留本次选择；进入其它房重置。`RoomCleared.Detail` 返回原战斗节点 ID，随后单房 `Completed`，不推进旧三层。无经验、物品、任务、世界状态写入。
3. `BeginRoom` 生成敌人后 `ResetCourt()`。`UpdateEnemies` 只在 `inCourt` 时整房 `AdvanceCourt(deltaMs)`，**每 tick 一次**，否则沿用原分支。`ResolvePlayerHit` 在循环前用 `StrikeCourtProps(centerX, reach)` 清场地物；命中测试通过后在普通伤害与破势逻辑前调用 `CourtPlayerHit(...)` 并跳过原分支，避免二次结算。新范围技也要走同一清场及角色判定接口；尚未接入新技能包。走路、追斩、受击位移写回统一经过 `CourtMove`。精确锚点见 `verify.py:adapt`，汇合时只合并一次共用入口。
4. 追斩蓝不足 20 时在取消普攻前返回。清空敌人后拒绝再续招，保留当前收招：否则每 tick 持续给 X 会令原 `CheckRoom` 永远等不到 `Action.None`。副本仅给本章加清场保护。汇合时协调各章共用费用和清场判断。

## 给表现层的预警与判定约定

战场脚底坐标，左上原点。`EnemyWarning` 与 `EnemyAttack` 的 `Detail` 为招式 ID，坐标取锁定目标；`StateMs/StateDurationMs`、`CurrentAttack`、`TargetX/Y` 与 `Facing` 分别描述进度、招式、落点和朝向。招式预警末判定一次，75 ms 表现后转入恢复。窗口均按有效战斗时间；受击停滞和顿帧沿用 M1。

- 月镜影有实影；`CourtReflection(mirror,out x,out y)` 返回的无影倒像每镜同时至多一枚。刀触即散，不触发回蓝、追斩或击杀；真镜正面防御到停转，背面可提前击中。映月和汲能的椭圆半轴沿用 `ResolveArea`，分别为 `RangeX/2+12`、`RangeDepth/2+10`。汲能仅实际掉血时扣 40 MP，下限 0，格挡有效。
- `CourtWall` 非空即占用唯一一对墙的名额，`Active=false` 为预告。上下两片的横坐标为 `[LeftX,RightX]`，纵向是从战场边界到缺口的两段；`Upper/Lower` 标识存留。`[GapTop,GapBottom]` 含端点可走，缺口宽 56；亮边方向按实际落墙轮换。落墙时只伤墙内脚点一次，之后 2020 ms 封路，刀触可拆，主人死即清。复写吏可提前破招，守晷人的封时镜须走缺口或拆墙。无额外敌人或奖励。
- 弧斩是沿锁定朝向的前半椭圆，半轴 `RangeX`、`RangeDepth/2`。三招正序为弧斩、汲能、封时镜；生命不高于 50% 时旧预警与墙清掉，过渡 900 ms 后从封时镜反序。每轮按**槽位**取 720/960/1920 ms 恢复，只有第三招结束后 `CourtCoreOpen=true`；此时可完整打伤害，其他时段普攻/追斩为 45%，破势仅在汲能预警可中断。断环也保留 960 ms 停顿，下一招继续。以上为候选平衡值。
