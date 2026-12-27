# G11/Fix · J30 修正版首胜备份复验 · 2026-12-26 上海

**原 G11 矩阵和双席首胜备份专项均通过。** 合计 9 对独立合成档、24 间正式房、18 胜、48 次短断、6 场练习通关。25,896 帧连续模拟与房主逐帧相同，546 份 v6 快照、18 份胜单、36 份确认可复核。15 名新通关角色各得一次首胜，3 名已有单通结局的角色没有重发。可交 J33 修正版开发预检。

|同版实跑|正式房/胜局|短断|逐帧|v6 快照|结果|
|---|---:|---:|---:|---:|---|
|[原 G11 矩阵](../progress.md)|15 / 12|33|17,158|366|双剑、剑召、双召，各跑双新档与单通带新档；不同回响、金币、材料与预设；先写未确认、未写断开、锁档、锁确认、补领、换主、同票和跨局重放。9 新首胜、3 已单通，6 场双钟练习均未写档或发回响。|
|[双席备份专项](Recovery.cs)|9 / 6|15|8,738|180|三配队各 2 个新角色，同局各一次首胜，6 次备份写锁阻断确认、6 份损坏主档均从备份恢复；补发原确认及换主再战均无重发。|

专项先在同一局写入两人首胜，保留主档与旧备份。分别占用各自写锁走实际 `ConfirmExpedition`，确认不得提前退休，房主保留两份原票。解除锁后短断重连，重领返回 `AlreadyCompleted`，以交互键确认，主档与备份必须逐字节相同，两席交班。退组后只截断新建私有名册里的两份合成主档，再按同一角色打开；须 `RecoveredBackup`，损坏时重领 `Retry`、确认拒绝，`SaveNow` 后主档和备份恢复为首胜字节，并保留损坏原件。重开原房主无待领，重放两份旧票仅 `AlreadyCompleted`。换预设再换房主，新局旧票被拒，新票只确认；无额外首胜、回响或库存变化。

## 复验

项目根 `D:/dnf`，`master@0ae590c`，Windows、Python 3、.NET SDK 8。只读 `.agents/tmp/p4-j30-fix/Project`，2,235 项父清单 `69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389`；149 项编译输入清单 `47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047`。`ExpeditionSettlement.cs` 为修正版 `78763188…17793`。前后检查原 G11 的 9 项清单 `0665251194c99aee739738b77f6794579f01ec33a9a6053f0d9f2904a5a9005f`，其原驱动仅在进程内改用新冻结目录和清单。沿用 J31 的测试菜单与 J30 渲染替身。本包无运行时代码变更。

```powershell
python -B -X utf8 .agents/plans/p4/next/G11/Fix/verify.py
python -B -X utf8 -u .agents/plans/p4/next/G11/Fix/run.py
```

前者只读检查[清单](evidence.sha256)及两组证据。后者新建 `.agents/tmp/p4-g11-fix/run-*/`，先直接合编原 G11，再于 `extra/` 私有驱动增设专项入口，重新对账。留档 `run-ueavyzi5` 退出 0，另一次独立专项 `probe-d47qn_0z` 也通过。局号、身份和帧数随实跑变化。

- 原矩阵：[逐席日志](evidence/faults.csv)、[输入与帧对照](evidence/frames.csv.gz)、[练习结果](evidence/practice.csv)、[快照及账本](evidence/records.zip)。
- [专项原件](evidence/recovery.zip)：`recovery.csv` 用 `case,event,client` 索引 180 份 `saves/`；另有 `frames.csv.gz`、6 份战果、12 份确认及 `copies/` 的 78 份文件。`first/blocked/acked/damaged/restored/resent` 分别记录初领、阻写、已确认、主档受损、恢复、重发确认时主备字节，`rejected` 为损坏留底。

仅合成档和同进程 `127.0.0.1` TCP，不含实体双机、断电、真人、Unity 或 Player。回退沿用 J30/Fix 原件，保留配套合成档及账本。仅写本包和个人临时区，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界在此交接。
