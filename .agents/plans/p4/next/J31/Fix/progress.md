# J31/Fix · J30 修订候选双端复验

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。**同版本机 TCP 30/30 通过，双席首胜确认及主档损坏恢复通过；世界修桥有独立的备份回退边界。** 交龙、J33 同版复核。旧 [J31](../progress.md) 记录未改。

只读 [J30/Fix](../../J30/Fix/progress.md) 的 `.agents/tmp/p4-j30-fix/Project` 候选。核对候选旁与 `J30/Fix/evidence/` 两份清单，逐项校验 2,235 个候选文件 `69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389`、149 个编译输入 `47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047`。原 J31 清单摘要 `cf2a71743c1db45fd47ab44fc107546d2d0419fd3121e6060316fcf29308c293`。版本串仍为 `0.9-J30 / DuskHall1 / E2 / v6`，两端按指纹配对。

## 同版矩阵

Windows、Python 3.13.2、.NET SDK 8.0.408，运行目录 `.agents/tmp/p4-j31-fix/run-8suv1pcx/`。复用 J31 的真实双端大厅、`RaidPilot`、渲染替身和独立回环端口。SS 双剑、SM 剑召、MM 双召各五种工况，按同一对 Lv50 合成档先客户端 0 后客户端 1 当房主，稳定席位按 PlayerId 排序。角色种子 103、锻造盐 19、`build_a/b`；房间种子取 `Guid.ParseExact(room,"N").ToByteArray()` 前八字节 `UInt64`。每房先战败，再双席投票换号重试。

|工况|房间|败后重试|胜利回厅|说明|
|---|---:|---:|---:|---|
|normal|6|6|6|回环直连|
|rtt120|6|6|6|中继按 120 Hz 模拟往返 120 ms，单向实排 7–8 tick，均值 7.19878；最后协议 RTT 117–125 ms|
|jitter|6|6|6|中继双向各 60 ± 35 ms，FIFO 种子 7/61，实排 3–12 tick|
|drop|6|6|6|第二阶段、保存前、已写未确认各短断一次，共 18 次原局恢复，32–170 tick 后两端重新同步|
|returns|6|6|18|每房连续三次入场、结算、回厅|

72 局，1,980 条双端事件、72,307 对逐帧输入。胜局两席看全六段、各换位两次并造成核心伤害，胜败终帧及回厅末序号一致。每房双方同帧请求及重发修桥，共 120 请求、30 次房主世界交付；每房仅 1 根绳。30 败无票，42 胜、84 张个人票及确认；30 个首胜、54 个重胜。正常结算回城重读均保留修桥、构筑及首胜，只有第一次写入结局标记和个人键。

## 主备恢复与边界

在原矩阵 `Save("written")` 及 `Save("home")` 两处添加 [Recovery.cs](Recovery.cs) 观察点，不改运行时代码。每个首胜席位写主档后、确认前，备份仍是对应胜利终帧的未领奖档。锁住本席 `.writer` 时 30/30 次实际 `View.Confirm` 均被拒，票仍待发，主备内容不变。解除锁后经双席 Z 键正常确认，30/30 席首胜主备逐字节一致，结局和原首胜键各 1。

每胜每席另复制当前主备档至独立私有路径，只截断副本主档。84/84 次加载返回 `RecoveredBackup`；在主档损坏时重放原票返回 `Retry`。`Campaign` 重新读入、`SaveNow` 修复后原票均返回 `AlreadyCompleted`，二次确认的 `firstRun` 仅原首胜局为真。重开主备一致，个人键及结局均唯一，原账本无待发票，正常在线两端原档未被改写。

**世界进度单列：** 84 次恢复中 63 次备份等于当时主档，21 次等于新房主修桥前的整档，涉及 15 个换主后的房间（反复回厅含多次采样）。可查 `recovery.csv` 的 `SS-normal-1 / round=1 / client=1`：换主时备份已经有原首胜，修桥产生新的主档，重胜确认只检查备档保有首胜，无需同步后续世界进度。此时额外损坏主档回备，`bridge` 回到 `unselected`，`bell_cord` 从 0 回到 1；结局和个人键不丢。正常回厅未发生此回退。该修订能保证首胜恢复，不能据此保证最后一笔世界写入也零回退。

## 复算和记录

在项目根运行，第一条只读核清单并复算，第二条在新的私有目录编译并重跑整批。排障可在第二条后加 `SM drop`，只跑两种房主，不计整批验收。

```powershell
python -B .agents/plans/p4/next/J31/Fix/verify.py
python -B .agents/plans/p4/next/J31/Fix/run.py
```

[清单](evidence.sha256) · [30 房矩阵](evidence/matrix.csv) · [逐席事件](evidence/events-j31.csv) · [逐帧输入](evidence/input.csv.gz) · [492 个主档快照及 42 胜、84 确认](evidence/settlement.zip) · [84 席次恢复记录](evidence/recovery.csv) · [252 份确认前备份、确认后备份、修复主档](evidence/backups.zip)。`case+round+client` 关联恢复与事件，`start=round+1` 对输入，`round=0` 为败局；`send0/1` 按客户端，`appliedSeat0/1` 按稳定席号。`delayMs` 是模拟目标，`hostRtt/guestRtt` 是协议观测，不能外推实体网络。

本机同进程双端，仅合成档。未运行 Unity、Player 或实体双机，J31-R 及 3/4 人支持仍待验。无工程安装变更，回退采用 J30/Fix 约定。token 用量或压缩阈值不可读取，无法精确判断 90%。
