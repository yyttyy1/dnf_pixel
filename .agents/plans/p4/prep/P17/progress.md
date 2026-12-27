# P17 · 正式远征双席集结与返场

2026-12-26，D:/dnf，`master` 工作树。供 P19、J44、J45 接入。隔离开发通过；J26 同版、J30 联调与 J45 双机未验。

根目录执行 `python -B .agents/plans/p4/prep/P17/check.py`。每次新建 `.agents/tmp/p4-prep-p17/run-*/`；本轮 `run-l_84x8k_`。[输入指纹](Checks/inputs.sha256) 路径相对 `.agents/`，J23 清单 `0be22486…77d22`，核对所取 762 项；J43 以 `J43.patch` + `overlay` 重放，核对 61 项增量，含 J22 大厅和 J42 换图。J43 仍按本次指纹的参考包使用，未把它作为锁定验收版。沿用其 J16/J07 合成夹具和 J23 编译响应文件。接入后 [18 项差分指纹](Checks/wired.sha256) 相对隔离工程。C# 9 联编 174 源通过，3 条既有 `M4Game` CS0169。

[395 项断言](Checks/results.txt) 和 [50 条逐席轨迹](Checks/trace.csv)：

- 两个独立合成 Lv50 剑士档互换房主。J22 的 F3 进入大厅页，阵前和出生点各一席；J43 的实际地图、导航、交互键和读图调用，四扇单人门逐一拒绝。注入去程缺前景、回程缺镇灯图，均可绘制原图并重试；提交后漏一席应答，同序号补发。到埠 `(296/344,224)`，北院同时确认只锁一局，断线后保留局号，退出 `(296/344,140)`，回镇 `(782,602)`。埠内重连保留已移动的脚点并过滤长按。两档主文件逐字节一致；`claimDelta` 是既有战役领取项差值，不代表 P15 账本测试。
- 主机状态机另测 14999/15000 ms 分界、取消、旧房旧票、错席、离圈、先后抢门、构筑拒绝、短断跨提交、重试投票、首胜和再战混队、先确认首胜者短断、退组、房主离场。首胜席 `(720,728)`，另一席 `(782,602)`；首胜交班仅依据外部已确认的权益。结果与发奖回调为测试替身。

## 接入顺序

1. P19 单独合编 `Runtime/*.cs`（仅依赖 System）。J26 通过后在新建的 `.agents/tmp/p4-j44/<批次>/Project` 或 `p4-j30` 副本执行 `python -B .agents/plans/p4/prep/P17/wire.py <副本路径>`，已包含 Runtime，不能重复添加。脚本要求原始锚点唯一，失配先对照同版 J43 合流，勿强套。J43 侧分离 `PrepareTown`/`PrepareQuay` 预载与发布，保留旧贴图至提交，取消只处理预载。独立 `J43/*.cs.in` 适配同程序集内部成员。
2. P14 完成正式握手，以每个房间实例唯一的 `roomId`、稳定玩家 ID 创建 `new QuayParty(roomId,hostId,guestId,eligible,lockBoth)`。0 房主、1 客机。`eligible(i)` 接该席 `world.PartyEligible`、版本及 P16 构筑校验；`lockBoth(runId)` 在主线程同步原子锁定，不重入。成功再接 P13 的同局号；不在开门按键上直接创建战斗。
3. 选正式模式后从 J22 大厅页或南街 `M4Game.JoinExpedition(ticket,send)` 返回 `QuayEndpoint`，练习连接占用时拒绝。`send` 排队原票与 `QuayCommand`；有序送主机 `Dispatch(sender,ticket,command)`，不可用新票替换旧请求。房主以非缩放毫秒推进 `Advance(ms)`，每席消费自己的 `endpoint.Apply(party.Snapshot(i))`。重连 `Disconnect`、`Reconnect` 后重送当席快照；丢应答可重发同版快照。`Landing` 只标实际落点，不能每帧覆盖行走。战中位置由 P14/P13 恢复。
4. UI 调 `endpoint.Choose(Ready/Cancel/Retry/Home/Leave)`；近阵与开门沿用 J43 提示、当前交互键和鼠标，`Track` 只上传圈内状态。房主 `Finish(runId,won)`；败局进入 Results，胜局逐席核对 P15 的局号及玩家凭据后才调 `Settled(ticket,firstWin)`。两席一致才重试或回镇，不一致则原门外解散；关房或恢复超时用 `Close()`，断开端本地 `Dispose()`，未决凭据回 P15，埠中可南阵回镇或暂停脱困。

## 限制与回退

本包是状态机和接入差分。正式模式选项、准备/战后按钮与 P14 网络泵由后续正式合流绑定；未接之前不增加玩家可见入口。离线测试 J22 的练习连接标志、引擎输入与图像绘制使用模拟边界，贴图只检查读取、尺寸及绘制调用；未运行 Unity、Player、实际 TCP、真人或实体双机。P19 合联和 J26 锁定后的两职业、同版三配队、实战与记账另验。回退时停用适配、销毁两端并重建未接入的 J26 副本，不迁移档案。未改根工程、其他包和共享记录，未提交。

token 用量或压缩阈值不可读取，无法精确判断 90%。
