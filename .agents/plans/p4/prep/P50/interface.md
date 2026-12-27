# P50 · V15-Trace

`DnfPixel.MirrorTrace`。P55 可读取 `events.csv` （`case,run,seat,tick,actor,skill,action,command,pet,segment,attack,target,kind,phase,amount`）和 `origins.csv`（`skill,segment,actor,end,reason`）。`actor` 为 `owner`、`command` 或 `pet`；手令的 `segment` 为空，`phase` 只是说明。`kind` 包括 accept/segment/free/hit/expire/cancel/lock/swing/block。只作原招对照。

V15-Join：`wire.py` 的 `apply(project)` 只接已装 P23、P39、P48 的独立临时工程。给本局每个固定席创建 `new TraceRecorder(battle, run, seat)`；run 为本局正整数且重试换号，seat 为 0/1。原 `battle.Tick` 自动记录。可选 `recorder.Mirror(frame)` 在同拍战斗后并入 P48 的原始 `MirrorFrame`。`recorder.Finish()` 返回本席 `ReviewTrack` 并解绑；离开不用回看则 `Dispose()`。仅在结算后打开 `new ReviewPanel(track)`，按席位分别切换；主循环调 `Advance(seconds)`，OnGUI 调 `ReviewScreen.Draw(panel, rect)`。

P69：面板 `event Action<ReviewCue> Cue`，`ReviewCue` 为 `Open,Seek,Play,Pause,Close`。只在用户操作时发；游标经过命中不重触战斗音效。
