# Journal · 2026-12-27

J34 `a75543b2…` → WinSword/Entry → Route → `Journal.patch` → `Runtime/JournalBoard.cs` 放到 `Assets/Campaign/Runtime/Features/Market/` → Hub。由 Hub 按包安装。保留街头、公告栏、手记和 Hub 的入口，均复用 P73 `Shortcut(4)` 或原对话页；分类、计数、详情、改键、逐页、单目标追踪与取消共用 `ReadJournal`。公告栏实际交付仍走原事务；手记只读，不新增任务档。

联合验证见 [Route](../Route/progress.md)、[结果](../Route/results.txt)。`JournalReplay.cs` 在 `Route/verify.py` 中随 P73 原录制器执行，覆盖四章在途与 43 项已完成详情、翻页、分支焦点、改键与解绑、传闻、委托册领章、取消、失败重试。离线录制控件和保守宽度检查，未启动 Unity/Player，实机字体与鼠标手感待验。

回退使用 Hub 的 `--undo`；单独拆包时先退 Hub，移除本包新增文件和对应 meta，`git apply --no-index --reverse` 逆 `Journal.patch`，再按需退 Route。合编副本已核对两份逆补丁逐字节回到 Entry。
