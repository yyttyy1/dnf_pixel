# P41 · 三桩阵接口

`DnfPixel.SummonTactics.RangeDrill` 持有 `BattleSimulation Arena`，`Campaign.Range` 非空时活动。接 `public event Action<RangeCue> Signal`，`readonly struct RangeCue` 的字段为 `int Tick`、`string Kind`（`open/swap/warning/block/hurt/escort/hit/clear/fail`）、`string Target`（`near/far/owner/escort/room`）、`float X,Y,Amount`。每拍按实际命中目标派发，`Tick` 从 1 开始；护垒另走 P39 的 `Arena.OrderSignal`，同拍注意去重。`Campaign.StartRange` 在第一次 `Tick` 之前执行，新开与重试都产生新实例。

入口 `wire.py` 的 `apply(project)` 接在剑士两招、P39、P40 后，不修改上游。道场对话增加一个子目录，复用 `Campaign.Command`、`SkillLoadout`、`SummonGear.Attach`，战斗中交互仍为护阵，结算后重试或交互返镇。
