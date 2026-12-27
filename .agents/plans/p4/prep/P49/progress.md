# P49 · 双影馆独立房型 → V15-Pair

2026-12-26 上海，D:/dnf，master@0ae590c，未提交。仅写本包与 `.agents/tmp/p4-prep-p49/`。交离线开发实物，**未签收 V15；双人房默认关闭**。已对齐 P48、P56、P57、P69。未改上游、根工程、存档或共享记录。

**复验**：工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P49/check.py`；带 `--smoke` 限剑召、1 席房主五工况及专项，`--build` 仅合编。每次在个人临时区新建合成档，网络只用 127.0.0.1。复用 G10 校全量 J26 2165 项（candidate SHA-256 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`）、P19/E2、J29、G10；J44 已含 P17，编译只留一份；J28 会话与控制器、J27 四参 HUD、P48 真实战斗、P56 唯一牌契约和 P57 三源同编。依赖见 `evidence/dependencies.sha256`，全输入 [inputs.sha256](evidence/inputs.sha256) 指纹 `baba0ce868f350427b8a30c05891899c7324be01506ce52ad508bbb1b1314c09`。本轮目录 `run-c9gpkj0f`，无真实角色或设备数据。

**已验证**：Windows64 C# 9 离线编译 226 源、.NET 8 驱动合编 232 源，只有基线 M4Game 三处未使用字段。 [双端矩阵](evidence/pairs.csv) 30/30：双剑/剑召/双召 × 固定角色席 0/1 任一当房主 × 正常/模拟 120 ms 往返/模拟抖动/短断/反复回厅。TCP 双端同进程，本机转发模拟延迟。矩阵 72 次建局，30 败后换局号重试、42 胜、84 次拨镜和破屏、18 次原局重连；[逐席记录](evidence/stages.csv) 同列两端序号、印位、方向、亮屏、操作者和点亮帧。每局双人同时按、重复按，验证每轮一次拨镜、客机补事件、双方终局帧相同。重载后剥离唯一名牌键，完整档编码等于入场前值。

[专项](evidence/play.txt)：拒绝错版、旧正式远征双向混连和维修请求；真实破屏练习即使胜也不收票；双方轮流测试房主中途退出、客席明示离队在下一次留位重排，房主保原席单通，离队者无票；房主账簿阻写、客机待领和主档写锁、已写未回执，重建房间时交换座号不能补领，原席重入大厅原票可续，单人后领同名牌去重。[原远征回归](evidence/formal.txt) P19 剑召正反房主正常 2/2，E2 错席双向拒绝。未声称 J31 全量复验。

**同版接线**（在 V14 冻结副本上由 V15-Join 唯一接入）：

1. 先落 P48 单人、P56 公共牌、P57 事务；取已含 E2 → J29 → G10 → J44、J28 的同版 Runtime，执行 `python -B .agents/plans/p4/prep/P49/splice.py .agents/tmp/p4-v15-join/Project/Assets/Campaign/Runtime` 一次，再放入本包 `Runtime/*.cs` 同程序集。脚本核对唯一锚点，拆出 G10 原客席持锁适配，扩展账簿类型，复用原握手摘要，`ExpeditionSession` 以 partial 接演武构造。勿重复贴 E2、J27、J44 或本次检查脚本的夹具。锚点有改动须对齐后重验。
2. 大厅选择 `MirrorPair.Kind`（`mirror`）才建 `DnfPixel.MirrorHall.MirrorPair`。配对席按角色名册排序，不按连接序；传游戏公共配置、原始 Campaign 字节、当前角色 service、当前 `game.Sides` 作为 `sharedStore`、双方 `ExpeditionOwner`、J44 真实 walkmask、房主独立收件根。`twoDeviceVerified` 默认 false，由同版实体双机签出决定，测试夹具的 true 不可抄作发行值。`Listen` / `Join` 后每帧 `Poll`，短断客席 `Reconnect`，只用 `View` 当前票；本地设置/失焦清键不暂停。版本串 `mirror/1/`、输入掩码、命令包均与正式房隔离。正式入口继续 `ExpeditionSeat`。
3. 镜房握手完成后关闭大厅，单独构造 `MirrorMap(pair,world,canvas)`；只驱动这一组 `Poll/Apply`，不同时走 J44 正式 `PumpExpedition/ExpeditionPanel`。原集结 `Travel(票,Ready)`、南阵、双端预载与回程经 J44 `QuayEndpoint`；两端分别在摆渡牌边先预备 P48 `M4Game.MirrorPairPanel`，每帧 `MirrorMap.Apply(本机新按确认,本机面板已就绪)`，等近牌应答再确认，北院不能开局。`View.Map` 战中为 `mirror_hall`，`View.Quay.MapId` 仍是保留的底图；退出落 `(296,224)/(344,224)`。`panel.Draw(view.Frame,pair.LocalSeat,外观0,外观1)`；P69 每 `Quay.RunId` 新建一次 `MirrorSounds`，`Push(view.Frame.Value,view.Recent)`，Recent 保留原 Tick、Seat 与最近 12 拍事件。客席主动离队先 `Travel(票,Leave)` 待房主接收再退，房主 `Detached` 后以本机映射输入 `ContinueAlone`，后续 `Claim()` 只走单人纪念；`Return(Lobby/Town,导航)` 导回本机；同步释放 map/panel/pair。
4. 只有 `MirrorMode.Full` 完整胜才落本局账，`journalRoot/mirror` 与旧账隔离；票 `mirror.v1.<base64(run)>.<base64(player)>.badge.<characterId>.<N GUID>`，旧票读取器拒绝。终局 `Claim()` 经 `SideStore.FinishPair`，读回主档后才 ACK，重复原请求只补回执。写锁时保留待领页不放弃或切席。重启按原名册原房主重开镜房，若大厅 `View.Ticket` 非空，先 `Claim()` 补原票再准备；无票不恢复残局。换席、换角色不能代领。`MirrorClaim.Recover` 只读原房主账簿，不上传角色存档。

**待验与回退**：本包实测逻辑输入、J44 票和地图协议、J26 步行掩码；地图适配代码合编，未运行 Unity、Player、场景菜单或角色实绘，没有实体双机、真人手感、V14/V15 同版验收。正式合流另接大厅选择、绘制和导航、P69 声音、旧版迁移与新技能构筑复验；未验保留房型关闭。失败丢弃合流副本，恢复 V14 程序和对应迁前副本，保留新档、原票与 pending，不降级覆写。token 用量或压缩阈值不可读取，无法精确判断 90%；交接仅留本独占区。
