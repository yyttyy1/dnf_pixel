# A · 铜铃青釉 · 2026-12-27

`TownStreetHud.cs` 为独立增量，`DnfPixel.Adventure.M4Game.DrawTownStreet()` 由 TownJoin 在 `TownHud` 的自由行走分支调用。依赖已存在的 `StreetRoute`、`RouteDirections`、`GateAdvice`、`ResidentStreet`、`VisitResident` 和 TownEnamel/TownFrames 的两份绘制类。不需要修改 `JournalHud` 或 `ResidentStreet`。原游戏逻辑、改键、任务状态、存档及角色选择沿用已有接口。角色铭牌按当前职业显示，门前提示自适应按键，消息按文字高度换行，点击任务签可开任务或相应委托。

以 1280×720 南门为基准：右上六个按钮中心为 `(901 + 66*i, 45)`，依次换景、切换步跑、地图、任务、冒险册和设置。任务签 `(212,660)`，交互 `(640,660)`，青棠 `(730,288)`。鼠标停放 `(640,10)`。

首稿已独立检查 `run-walk01/Project` 原 Campaign 源码加 `TownStreetHud.cs`、`TownFrames.cs`、`TownGlyphs.cs` 及 TownJoin 的静态 `TownLook` 声明，使用 .NET SDK 8.0.408 Roslyn 和原 Windows 编译引用，退出码 0。输出在 `.agents/tmp/p4-townhud/`，不作运行包。合流编译、Unity、Player 实拍由对应组负责。未写入基准工程、存档或 Git。token 用量或压缩阈值不可读取，无法精确判断 90%。

二稿：对照首轮 `town-41vqu8ev/day-A.png` 与 `p4-townlookreview/ref-3games/368340.jpg`、`977880.jpg` 的角落留白，移除右上常驻六枚黑底字签及其无效点击区，悬停才显示“换景 · 城景与界面”等说明。左上铭牌 314×84 → 260×72；普通任务签 388×84 → 372×78。提示首句、第二句分行，悬停说明避让人物；余下按键与游戏入口照旧。静态复核六枚图标中心不变，任务签原测试坐标仍在范围内。二稿由 TownJoin 接入后统一编译实拍，首稿编译结果不代替二稿验证。
