# P86 · V15-Pair 双影馆独立联机入口

2026-12-26（上海），D:/dnf，master@0ae590c。仅 P86 与 `.agents/tmp/p4-prep-p86/`，未提交，已通知龙、P85/87/88。**预制，双人默认关闭**。单人另由 P85 接入。未运行 Unity、Player、真人、实体双机或发布验收；不计入正式 V15 同版 30 组。

**调用**：P85 统一编排，P80（含 P78）→ P88.common(project,15) → P85.install_mirror/project、install_review/project → 本包 `join.py` 的 `apply(project)` → P87.wire.apply → P85 道场。实际用 P85.apply 时不重复调用。P86 只接受 P85 校过的未冻结私有 Project，复用其 transact：前置、唯一锚点、独立目标及 P49 清单均通过后再写。重贴与模拟冻结均拒绝，重贴前后源码指纹相同。28 文件：P49 五源、P86 两源及各自 meta，P49.splice 五处旧接缝，另改大厅、房间、面板、M4Game、CampaignHud、QuayTravel/Hud/Canvas、MirrorVisit 的私有副本。

**接口**：`M4Game.PairEnabled => MirrorPair.Available()` 保持 false；只有独立 .NET 合成夹具将开关替换为 true。开放后双人大厅新增创建/加入演武。`ExpeditionHall.OpenMirror()` 使用旧大厅身份、房名和地址，专属招呼后由 P49.Link.Adopt 接手同一 TCP，拒绝与正式房串接。固定角色席按两位 PlayerId 排序；仅额外传衣袖、肤色位和待领标志，武器从各席已核构筑投影。每帧 `PumpPair` 只走独立镜房；P49.MirrorMap 绑定 J44 双端预载、南阵、抵达、回程；禁北院，摆渡牌实际走图靠近并确认才开战。镜房按局清理音画和回看，P87 在 `MirrorPairEntry.cs` 贴观察、回看按键和绘制锚点。暂停/设置/失焦仅拦本机输入，客席主动退队先送当期票，房主在下一次留位接手，胜后走单人纪念。房主离开回厅。

**待领**：传入当前 `game.Sides`，不另建仓库。P49 独立 `Expedition/mirror` 原票、P57 `.side.pending` 和读盘核实后 ACK；`MirrorView.Outstanding` 只告知是否有人未确认。写锁不放弃结算。重启即使 game.Walking 为 false 仍可从待领页核原房主本机账或按原名册重开同型房，命中待领时只核原票、无战斗与地图；客机不得自领，颠倒房主不能代领。待领连接短断后单独补 Arrived。上一局无持久 pending 但 ACK 丢失时，两人以原房主重连同房型，补齐旧票才进入集结。若原房主账簿丢失，须恢复原件。

**复验**：工程根 `python -B -X utf8 .agents/plans/p4/prep/P86/check.py`。仅因 P78 全量校验要求，按 J30 `candidate.sha256`（ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c）在个人临时区全量复建。已跑 `pair-sua3kxhr`，P80 94、P88 40、P85 15+45、P86 28 项；C# 9 对引擎引用离线联编 272 源，仅 M4Game 3 个原有 CS0169。[输入清单](evidence/inputs.sha256) SHA-256 `2bf1f405dcb33320370e9642d39a09853d18856f9bc330d9cb88de2c2d4789c2`（相对 .agents），[编译源](evidence/runtime.sha256) `20a32595197760e953f263610f61e8093372fe5c7e4972b276e0a2e42b470020`（相对 Project）。

**[TCP 自测](evidence/play.txt) 11/11**：同进程双端 127.0.0.1。沿用 J30 键盘/资源记录边界、J30 Campaign 加 P57 待领门控、P49/57 实逻辑、实际大厅及地图接线；绘图、声音、键盘硬件用夹具，未执行 P87 历史与 P85 道场。验证旧远征正常入厅、误连双向拒绝、房主中退、本机房主写锁后离线核票；双剑/双召正反房主经南阵、北院拒绝、牌边进馆、短断续局与陈票拒绝、败后换局重战、胜后回镇；剑召互换房主均完成客机写锁、重建两席、丢 ACK、错房主拒绝、待领页再短断补领；双向离队后房主原席单通，客机无票，释放构筑与界面。界面实绘、音效、物理双机、V14→V15 正式接入与全矩阵留后验。

**回退**：丢弃私有组装副本，恢复 V14 及匹配的迁前档，保留新档、原账簿、身份与 pending。token 用量或压缩阈值不可读取，无法精确判断 90%；交接记录仅本独占区。
