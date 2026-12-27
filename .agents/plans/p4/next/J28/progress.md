# J28 · 双钟远征固定角色席与房主同步 · 2026-12-26 上海

**交 J30 合流。** J26 + E2 + J29 + G10 隔离联编通过。两种房主席位各开局一次、同局恢复一次、双方退出解锁；另验 8 组刚连上就离场。145 项协议检查、212 项输入与接线检查通过。[复跑日志](evidence/result.txt)来自 `run-acd4nv38`，只用同进程两端的 127.0.0.1 TCP、合成档与模拟按键。

## J30 接入和回退

1. 从 `.agents/tmp/p4-j26/Project` 五目录新复制到 J30 私有 `Project`；`candidate.sha256` 摘要须为 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。另按原目录形态放 P13–19，先贴一次 [Seats.patch](../../prep/P19/SeatCheck/progress.md)，核 E2 输入锁 `147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438`。J26 已有 LanPeer。`Driver.patch` 仅验证。
2. 从 `D:/dnf` 运行 `python -B -X utf8 .agents/plans/p4/next/J28/apply.py <私有Project> --seats <已贴Seats的P13至P19父目录>`。先校验未动的 J26 基础接口，再安装 E2 `ExpeditionLink`、`ExpeditionWire`、[ExpeditionControls](Runtime/ExpeditionControls.cs)、[ExpeditionSeat](Adapters/ExpeditionSeat.cs) 及 `.meta` 到 `Assets/Campaign/Runtime/Features/j28`，按[9 项增量](evidence/changes.sha256)复核。勿再编入 P14 两源；`--standalone` 只用于缺 P19 的独立检查，不能叠装。无共享工程文件改写。
3. 取 J27 的 P13/P18 与战斗挂接，P19 共享差分依次按 [J29](../J29/progress.md) → [G10](../G10/progress.md) → J44 接入。补齐对应运行源、适配器与 `.meta` 后在同一 Campaign 程序集联编。此处回放仅用 P13 原 `TrialHooks.patch`，正式由 J27 接管，不能再贴一次。`Validation`、替换键盘、测试夹具不入运行层。
4. 大厅固定两人角色席，双方传同一 `hostSeat`（0 或 1）、房间号、游戏版本和原始 Campaign.json 字节。用未按职业投影的共同 `CombatConfig`，传本地 `InputRouter`、`ProgressionService`，`ExpeditionSeat.Selected` 核本机名册与选中存档，`owner` 在前、`partner` 在后，稳定玩家 ID 不能用昵称或共用的 `default`。房主另给 `ExpeditionLedger` 和本局种子，调用 `Listen`；客机 `Join`。`LocalSeat = HostSeat ^ (Host ? 0 : 1)`，战斗及构筑回调已按角色席排序，禁止再换席；`HostSequence/GuestSequence` 仍按连接顺序。两端使用同一 E2，正式连接独立于练习。
5. J44 在世界层负责读键，游戏线程每帧只调一次 `seat.Poll(未缩放秒数, 有焦点, 设置中)`；战斗自动转 `Frame`，独立驱动用 `Frame` 时勿叠调。暂停/静音走 `Controls.LocalAction`，菜单或失焦也继续泵网。界面只用当前 `View` 和 `Send(ticket, command)`，客机开门与重试经 `GuestBuildGate`，勿覆盖 `SnapshotReceived`。结算在本端解锁后按 J29 `View.Claim/Confirm` 处理。
6. 房主以 120 Hz 推进，每 6 tick 默认发快照，断线保席 15 秒。客机原对象 `Link.Reconnect()`，同局补齐前 `View` 为空，`HudView` 仅绘制；松开所有映射键后按当前图票重新 `Arrived`，不得回放缓存。`CanReturn` 在关闭或重连时立即开放；显示 `Message`，调用 `Return(Lobby 或 Town, 导航回调)` 一次，主动离场也可直接调用。销毁时 `Dispose()`。无热迁房主或重启续战。

**回退**：丢弃 J30 私有副本，双方从冻结 J26 同时恢复，移除依赖 J28 的入口和接线；不可混用 E1/E2。J28 不迁档，不覆盖既存角色档或房主待确认账本。

## 证据

仓库根运行 `python -B -X utf8 .agents/plans/p4/next/J28/check.py`；每次新建 `.agents/tmp/p4-j28/run-*`。Windows64 C# 9 离线开发编译独立 185 源、联编 210 源，仅原 M4Game 三处 CS0169；.NET 8 协议驱动 5 源、输入回放 214 源。J26 2,165 项前后逐项一致。30 份合成 `save.json` 均 v6。联编用原键盘；回放只替换物理 `GetKeyDown/GetKey`，仍过映射、存储、指令编码和房主战斗。

| 场景 | 实得 |
| --- | --- |
| P14 协议，A/B 互换身份，默认房主席 0 | 直连、模拟 RTT 120 ms、再加单向 ±35 ms 抖动共 6 组。FIFO 字节中继种子 7/61，延迟组单程 7–8、3–12 tick。验证重复/旧局/旧连接、静默清键、未到首快照断开、在途重试丢弃、15 秒到期。旧报文是解码入口回放。 |
| 入场反例 | 错游戏版、表、房主席、对方角色、缺第四章收尾 5 项均双端拒绝，开局和推进均为 0。角色键参与规则摘要，因此错角色返回规则不匹配。 |
| 剑士 A 席 0、召唤 B 席 1，种子 103，房主席各一次 | 同名两角色从合成名册读取，右移分别 J/K，普攻 L；旧键无效，短按只触发一次，召唤长按持续。设置与失焦各 16 tick，房主继续移动并推进 32 tick。短断恢复两次均 `elapsed 53→66`，客席 X `549.33→549.33`、MP `100→100`，按住重试仍阻塞；松键重新到图后可移动。两房最终连接序号均 142/64；房主回厅、客机返镇，锁清零，无 `.win`。 |
| 立即离场 | 房主席 0/1 × 房主/客机先退 × 正常/静默共 8 组。4 组收到离场消息，4 组无告别包时直接从重连状态返回；每组另一端仅导航 1 次。退出动作验证至导航回调，未实切 Unity 场景。 |

[220 项输入](evidence/inputs.sha256)、[独立 7 项](evidence/standalone.sha256)、[联编 9 项](evidence/changes.sha256) 与 [4 项生成源](evidence/generated.sha256) 已逐项复核，均与 `run-3twb_zzo` 相同。输入中 `Assets/` 指挂接前 J26，`Seats/` 指本次补丁后树；生成源包含两个 Trial 挂接点、E2 测试帧与测试键盘。原回放补 E2 第 11 字段、让出 TCP 调度、离场前预排空三帧；另由 [Controls.cs](Validation/Controls.cs) 独立覆盖无预排空的 8 组。收尾仅补日志解码、逐组追踪与清单，运行源未变。局号、网络序号、回调时机随重跑可变。[包清单](evidence.sha256)相对本目录。

本包未验 J27/J44 最终增量、实际大厅及地图导航、胜局补领全链、实体双机、真人、Unity 或 Player；J30 合流后由 J31/J45/G11 同版复验。`D:/dnf master@0ae590c`，仅写 J28 与独占临时目录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
