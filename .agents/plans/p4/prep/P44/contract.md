# P44 · 逆桨艄公

`DnfPixel.MistCrossing` 直接引用 P42 的 `MistContract.cs`。`new PilotBattle(route, signal, summoner, config, build, slots, attach)` 锁定角色、路线与已试的信号；`Room` 交角色显示，`Step(CombatCommand command, bool interactDown, Action<CombatEvent> observe = null)` 每秒 120 步。交互键是主人本次按下或仍按住，按下至松开只认一次。`Result` 为 `PilotResult.Fighting / Victory / Defeat`。仅失败后允许 `Retry()`，换全新 `Room`；P42 每次接战保存 attempt，结算只发 `ResolvePilot(attempt, battle.Result == PilotResult.Victory)`。主动返埠移除本实例。

`CombatSliceView.DrawPilot(PilotBattle battle, bool stopped, WornAppearance worn)`、`M4Game.DrawPilotHud(PilotBattle battle)`；动作与 HUD 读同一张 `battle.Pilot` 快照。`P4/MistCrossing/pilot`，Point 32 PPU。

P67：每次 Step 之后读 `battle.Pilot.Tick / Round / Phase`（int，1 起），`battle.Pilot.Cues` 是 `[Flags] PilotCue { None, Tilt, Lock, Flash, Light, WaveOut, Reveal, WaveBack, Hit, Open, Change, Victory, Defeat, Spent }`。同帧可能多位；序号按 attempt + tick + 位去重。锁桨后 72 帧出首浪，二相提前 120 帧亮缺口，已长照则无重复 Reveal。短闪成功无 WaveOut；二相仍会折浪。失败重开 tick 与 round 重新计。`Hit` 仅实扣，`Spent` 是落空的信号。声音系统不回写规则。
