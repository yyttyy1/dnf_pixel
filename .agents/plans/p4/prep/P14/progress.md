# P14 · 双钟远征房主同步 · J28 接入前开发包

2026-12-26 上海，`D:/dnf`，`master`。已在本机双端真实 TCP 回环完成 145 项检查，交 P19 适配。J26 锁版后的同版接入、J31 正式团本及 J35 实体双机仍待验。本包不写角色档、战斗判定或奖励，不启动 Unity / Player，不改根工程和其他包，未提交。

## 复跑与证据

工程根运行 `python -B .agents/plans/p4/prep/P14/Validation/check.py`。每次在 `.agents/tmp/p4-prep-p14/run-*/` 建新副本，校验 J23 清单及 `LanPeer.cs`，仅对副本应用 J22 的该路径差分，核对反向可应用及结果哈希。用 `D:/Unity/2022.3.62f3/Editor/Data/MonoBleedingEdge` 的 Mono + csc 以 C# 7.3、警告视为错误编译。运行 [Replay.cs](Validation/Replay.cs)，只用合成角色与可观察回调；不读取存档。指纹见 [files.sha256](files.sha256)。

| 输入 | SHA-256 |
| --- | --- |
| `.agents/tmp/p4-j23/candidate.sha256` | `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` |
| J23 `Assets/Campaign/Runtime/Features/lan/LanPeer.cs` | `e816d6ccc6104716a1e58917edc6f0acd9442ec74c9cfe1e990d2e1aaac18fb0` |
| [J22.patch](../../next/J22/J22.patch) | `25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7` |
| J22 后 `LanPeer.cs` | `dbbb2cd6b676f1d4240216731c2de42294213fc0b4897dd365dd81090f9da0d3` |
| [J24 relay.py](../../next/J24/Validation/relay.py) 的 FIFO 字节转发方式参考 | `0231923a6b8fa5ff4680261c54135673609f2d926d76c26739ee52718a38fed7` |

只核对实际使用子集，不代表全量 J23、J22 界面或 J24 战斗重验。正式远征独立用 `LanPeer`，与原 `LobbySession` 的 `L|1|`、练习的 `D|` 协议分离。沿用 `BellLink` 的帧间按键缓存、0.4 秒无样本清空与单次推进最多 0.25 秒策略。

[run-ypje3bkp 实际输出](Validation/results.txt)，退出码 0。一个 Mono 进程内两个独立的 `ExpeditionLink` 和 `LanPeer`，仅 `127.0.0.1:0`，A/B 互换房主。直连、120 ms 模拟往返、120 ms 模拟往返且单向加 ±35 ms 抖动各跑两组。延迟组按 J24 思路用 [ExpeditionLoop.cs](Validation/ExpeditionLoop.cs) 在连接两侧实际转发 TCP 字节，保持 FIFO；按模拟 120 Hz 注入，固定组单程 7–8 tick、平均 7.19，抖动组 3–12 tick、平均 7.58。不是实体网络 RTT；调度会影响转发批数与快照数。两端均验证开战、单次按键、长按、失焦不暂停、断开 45 帧后恢复、未松键拒绝新操作、同局新快照及请求确认传递。

另验错游戏版 / 规则版、重复身份、不合法构筑、UTF-8 载荷上限、同帧短按、静默清键、双方主动离开、房主消失与 15 秒席位到期、在途重试和按下沿丢弃、开局首快照未送达即掉线。主动离场前先由原传输处理已到的帧，避免未读数据使离房信号丢失；意外断线由限时恢复兜底。重复、迟到、畸形、练习、旧局、旧连接和异角色 / 异构筑 / 异局的返回报文另在测试专用 partial 类直接送入同一解码入口核验，不宣称网络乱序或物理丢包实测。

## 合入与回退

1. J26 后在同版副本核对 J22 `LanPeer`。把 [ExpeditionLink.cs](Runtime/ExpeditionLink.cs) 与 [ExpeditionWire.cs](Runtime/ExpeditionWire.cs) 同时纳入可引用 `DnfPixel.Adventure.LanPeer` 的 Campaign 运行程序集；两个 `partial` 属于 `DnfPixel.Expedition`。`Validation/` 不进游戏，P19 测试只需额外编入 `ExpeditionLoop.cs`。P19 跨包接 P13、P15–18，正式远征使用独立入口和独立连接，原练习保持原协议。回退撤销 P19 接线和本包两个文件，恢复 J26 副本；无存档或表结构变更。
2. 每端构造 `new ExpeditionLink(host, version, rules, playerId, build, keyMask, tapMask)`。席 0 房主、1 客机；用稳定 ID，不用昵称。版本、规则、角色、房间与局号各 1–128 UTF-8 字节，锁定构筑串 ≤10000 字节。房主在 `Listen(roomId, port, bindAddress)` 前设置 `ValidateBuild(seat,id,build)`、`Step(hostKeys,guestKeys)` 和 `Capture()`；缺任一则拒绝。前者由 P16/P19 按本地规则验证两个入席构筑，返回空或拒绝理由。`GuestOnlineChanged(bool)` 通知入席、失联与恢复，P17 恢复原席并更新切图票，P13 失联时清席位输入。`Join(address, port)` 连接。双方用游戏线程 `Advance(unscaledSeconds, keys, muted)` 轮询，设置/失焦传 `muted=true`，不可停泵。
3. 房主 120 Hz `Step` 自入席起连续推进，非战斗期由 P19 只处理所处阶段；`tapMask` 仅含单帧按下位，与长按位分开。房主 `SetRun(runId)` 对新局换代，旧局 ID 不复用。`Request(text)` 传 ≤1024 字节有序请求，交 `Command(seat,text)` 复核换图、开门、重试或回执资格，回调不应将客户端上报当成结果。`HostSequence`、`GuestSequence` 为各席最后处理的输入/请求序号，客机读最近权威确认。客机不跑规则。`Capture()` 返回 ≤11000 UTF-8 字节完整客席快照，包含地图与当前票、阶段、两席资源/技能/手令、贡献及该席待确认凭据；房主默认每 6 tick 推送，离散变化可显式 `Publish()`。客机 `SnapshotReceived` 或 `Snapshot` 由 P19 验证内层规则格式。`Revision`、`Tick`、`RunId`、连接代次和已确认序号由传输外层附带。
4. 客机失联后原对象 `Reconnect()`，房主自动在原端口等候，原席保留 15 秒，未能连接可在剩余时间内重试。客机恢复需同一房间实例、身份、原构筑和战局；开局首快照丢失时允许该席最后确认的局号请求**当前**快照，不接受旧战斗输入。补齐前 `Joined=false`；本端复位后的首次无输入采样解除 `WaitingRelease`。接入端需将开门/重试等 UI 缓存一并丢弃，只有新操作调用 `Request`。`Reconnecting / ReconnectMs / RttMs / Error` 供 HUD 使用。主动 `Leave()`、超时或握手失败 `Closed=true`，由 P17/P19 显示大厅或返镇出口；重建房间新建对象。无房主热迁移、进程重启续局或跨房复用。

本轮只验证会话和载荷传递；真实构筑重算、正式六阶段结果、地图落点、奖励落盘与幂等、全队人数安全节点由相邻包及 P19 同版复验。未验双进程正式团本、实体双机、真人、三四人。token 用量或压缩阈值不可读取，无法精确判断 90%。依独占目录规则以本文件交接。
