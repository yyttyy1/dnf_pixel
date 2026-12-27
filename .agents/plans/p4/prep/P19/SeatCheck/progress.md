# P19 补验 · 固定角色席与同档互换房主

2026-12-26 上海，D:/dnf，master@0ae590c。供 J28、J30 在 J26 同版接入前采用。原 P19 驱动只交换连接两侧的玩家和构筑，两个房间各用新档；原报告仅保留作旧基线。本目录是独立增量，未改动原 P13–19 的源码、报告、证据或根工程。

**终版 `run-6sahjdcj`：30/30 组通过。** [矩阵](evidence/matrix.csv) · [2,214 条轨迹](evidence/trace.csv) · [30 档核账](evidence/disk.csv) · [离线编译与回环日志](evidence/result.txt)。[207 项输入](evidence/inputs.sha256) SHA-256 `147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438`，[证据清单](evidence/manifest.sha256) SHA-256 `1cfb0f51c3b0becd42fa5a8f23fea49418b11667ae620150388bd88e0a14e99b`。Windows64 C#9 运行层 189 源、.NET 8 加验证 195 源通过，仅原 M4Game 三项 CS0169。

## 实测

- 双剑、剑召、双召 × 直连、120 ms RTT（单向 7–8 帧）、抖动（3–12 帧）、短断、反复回厅，共 15 对。每对角色席 0/1（`player0/build_a`、`player1/build_b`）和磁盘路径固定。每对跑两间房，抖动与短断先由 1 任房主，另三类先由 0 任房主。第二间严格 `Reload`，两名玩家分别保有自己任房主时的结算目录。两次错席握手均拒绝，30 组共 60 次互用对方地图票也均拒绝。
- 每组两席先后单独右移，仅客机按一次攻击。首拍 1:0 记在客机所属角色，超时败退 30 次均无票；双方同意后重开新局。42 胜两端见全六阶段、终帧一致、各两次换岗且核心输出为正。角色 0/1 到埠 `(296,224)/(344,224)`，退门 `(296,140)/(344,140)`，折线→返照分站 X 各为 620→755、755→620。轨迹中 `seat` 是地图票角色席，`connection` 为 0 房 1 客，`px/partnerX` 为本端战斗快照；伤害随时序可变，不要求两局数值相同。
- 6 组短断各含按住移动、胜局战中、领取前、写后未确认四次恢复，共 24 次。例 `SM-1-drop` 与 `SM-0-drop`：房主观察 `held → release-block → held-reconnect`，房主 X 从 544.5001 到 554.1669，客机 X 均为 544.5001，持续按键不能穿过重连。另核 6 次账本阻写无提前发票。共 720 次 HUD 投影与绘制，含战中断线两侧提示和房主继续操作。
- 逐笔核对 42 份 `.win` 固定按角色席排序，84 份 `.ack` 与票相符。84 次个人结算中首胜 30 次、只确认 54 次；另有 6 次写后未确认重载重试。30 档各一份原首胜键、一项结局旗标。初次回镇 `(720,728)`，后续与换房主后均为 `(782,602)`。两人共同请求修桥各房只扣发起世界一根绳，换房主后各自的世界分别完成一次。

## 接入顺序

1. [run_seats.py](run_seats.py) 调用原 [P19 构建器](../run.py) 的分步接口，改定私有工作区 `.agents/tmp/p4-prep-p19-seats/run-*`。先按原顺序从 J23 `0be22486…77d22` 重放 J25 五个差分、核 J25 `5ed7cac7…102a7d`，再套 J22 LanPeer、P13 钩子并拷入各包。逐项检查原 [205 项输入](../evidence/inputs.sha256) `d5d668cb…d02c9` 和原 [证据清单](../evidence/manifest.sha256) `204ea95d…485df`。只在新副本的 P13/…P19/ 同级目录执行 `git apply --no-index`，先 [Seats.patch](Seats.patch) 后 [Driver.patch](Driver.patch)。后者只改验证驱动，不能编入游戏。
2. **J28**：大厅先固定两名玩家为角色席 0/1，将同一个房主角色席 `hostSeat` 作为 `ExpeditionLink` 末参传给两端，取值 0 或 1。未传默认 0；两端都要升级到 E2。首次握手和重连均核这个值，拒绝 E1 和错席。连接顺序仍为房、客，网络采样、`HostSequence/GuestSequence` 和 `ExpeditionLoop.Tick` 保持连接语义。`LocalSeat = (Host ? 0 : 1) ^ HostSeat`，`PeerSeat = LocalSeat ^ 1`。房主的 `ValidateBuild`、`Command`、`Step` 回调已经转为角色席顺序，勿二次调换。
3. **J30**：`ExpeditionSession` 仍传房主本机服务、房主和客机的 owner，再按 `LocalSeat/PeerSeat` 排好名册。P13 战斗、P16 重算与本机锁、P17 换图票与落点、P15 胜局记录都用角色顺序。P17 构造参数改名为 `seat0Id, seat1Id`，具名调用需同步。世界交付仍以房主发起的世界为准。重连清客席、保留房主输入，未重新到图的客席不推进按键。P18 用 `Seat` 选本人战斗数据、`IsHost` 选房主提示与断线操作条。P13 只更正注释，P15/P16 无内部差分。

## 复验

工程根运行，沿用 P19 本机 Python、Git、.NET 8、Windows64 离线编译引用。脚本每次新建隔离目录，只建合成档。`smoke` 跑剑召双方各任房主，`--case drop` 可选单工况。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P19/SeatCheck/run_seats.py matrix
python -B -X utf8 .agents/plans/p4/prep/P19/SeatCheck/verify.py
```

第一条重新编译、跑本机回环并逐档核对，第二条只读复核本包封存证据。仅需重签时给第二条另传 `--freeze run-新目录名`，会再查原始合成档、双席胜局与回执，写入并读回本目录 `evidence/`。局号、序号与 TCP 时序可随运行变化。

## 边界与回退

同进程两个本地端，127.0.0.1 TCP，模拟 120 Hz；120 ms 往返与单向 ±35 ms 抖动由字节中继按逻辑帧排队。输入为 `RaidPilot` 和单席测试指令，近身、加载与抵达由命令模拟；未实走 J43、未测实体双机、真人、Unity/Player 或救援。互换房主发生在原房结束、另建新房时，不支持战中迁移。正式合流须核 J26 指纹和大厅名册来源，J31/J45/G11 同版复验，实体双机另记。回退时丢弃独立副本，或两端一起恢复合入前 E1 工程，切勿混用协议；无需迁移存档。

token 用量或压缩阈值不可读取，无法精确判断 90%；仅在授权独占目录内留本记录。
