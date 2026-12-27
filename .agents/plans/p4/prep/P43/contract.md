# P43 · 首战接口

`Runtime/*.cs` 与 J26 的 Combat、P42 `Runtime/MistContract.cs` 同程序集。战斗尺寸 1194×672，120 Hz。

```cs
var attempt = voyage.Attempt;
var crew = new CrewBattle(route, summoner, config, build, slots, SummonGear.Attach);
// 固定步。交互只传主人的按下沿，伙伴与菜单都不能代传。
crew.Step(command, interactPressed, observe);
if (crew.Won || crew.Lost) voyage.ResolveCrew(attempt, crew.Route, crew.Won, crew.Signal);
```

`DnfPixel.MistCrossing.CrewBattle` 公开 `BattleSimulation Battle`；`int Tick, Cycle`；`Route Route`；`Signal Signal`；`bool Won, Lost`。每步后读一次 `[Flags] CrewCue Cues`：`None=0, Raise=1, Lock=2, Strike=4, Cut=8, Light=16, Miss=32, Hit=64, Win=128, Loss=256`。Raise 起势，Lock 锁索或锁扑，Strike 钳合或扑落，Light 主人点灯，Miss 诱蛾扑空，Hit 主人受伤。推荐声音去重键为航次、地图 attempt、Tick 和单个标志。退出调用 `Retreat()`；失败只由地图开启新 attempt、重建同路线实例。

场景用 `CombatSliceView.Draw(crew.Battle, stopped, worn)`，`M4Game.DrawCrew(crew)` 在 1280×720 GUI 画预警和图鉴。首战不经过章节结算、养成、悬赏或持久化。
