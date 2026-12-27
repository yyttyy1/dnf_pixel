# J44 · 两席集结、换图和返镇

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。**交 J30 合流。** [J44.patch](J44.patch) `6056c8cf1fce1768db1dbc91d4850cdc7ae143247e8c564fd31eab3331a0fcea`。见 [25 项增量](changes.sha256)、[17 项封存清单](evidence/manifest.sha256) `8fbd213cdeb7bb8fd84e20254216a698977b071acb6185268100176cd91506d8`。清单相对本包，排除自身与本记录。旧 `run-tbxxn1y0` 仅联编；以 `run-y7ys402i` 为准。

## J30 接入

1. 以 J26 五目录 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` 新建私有 `Project`。另按原目录形态复制 P13–19，先贴一次 [Seats.patch](../../prep/P19/SeatCheck/progress.md)。按 [J28](../J28/progress.md) 装九项 E2 含 `ExpeditionSeat`，再贴 [J27](../J27/progress.md) 正式补丁 23 项。共享运行源自 E2 原目录顺序套 [J29](../J29/progress.md)、[G10](../G10/progress.md)，将 P15、P16、P19 三个 Runtime 的 C# 和对应 meta 编入同一个 Campaign 程序集。E2 已按角色席排序。勿二次换席，不另贴 TrialHooks 或 Driver，不编验证源。
2. 在根目录执行 `python -B -X utf8 .agents/plans/p4/next/J44/apply.py <J30私有Project路径>`。只支持未冻结的 J30/J44 隔离树。补丁**已包含 E2 P17 及 J43 接线**，不再跑 P17/wire、不重复复制 P17。不再改 P19。新增八个脚本及 meta，改九个现有脚本。`QuayTicket` 同程序集带 `MustReturn`，首胜混队也禁止另一席重开。`CampaignHud.cs`、`M4Game.cs` 等共享入口先按增量应用，再加 J30 接线。若要复现本包布局，P15/16/19 放 `Assets/Campaign/Runtime/Adventure`，meta 生成见 [build.py](build.py) 的 `add` 和 `link`。
3. J30 在本机角色选定、`game/keys/world/canvas` 就绪后按 [J28 名册契约](../J28/progress.md) 取得 `owner`，调用 `BindExpedition(new QuaySeat(host => new ExpeditionSeat(host, hostSeat, roomId, gameVersion, campaignBytes, config, keys, game.Service, owner, partner, host ? ledger : null, seed)), owner)`。名册、双方约定的 `hostSeat`、`roomId`、原始版本与表由 J30 提供，每个新房用新 ID，角色/名册换后重绑；本包 `QuaySeat` 默认仅回环。昵称和房名不参与身份。未绑定时只显示原练习入口。正式连接在 J22 双人大厅或南街阵提示打开；练习连接占用时拒绝正式入组；召唤席只露正式选项。
4. [QuayRoom](Hooks/QuayRoom.cs.in) 已在 Update 菜单前泵 [QuaySeat](Hooks/QuaySeat.cs.in) → J28 `Poll`，无需再推进或重设 `SnapshotReceived`。世界帧由 `WorldDriver` 读键，战中交 J28。`CampaignHud` → [QuayPanel](Hooks/QuayPanel.cs.in) 战斗分支调用 J27 `RaidHudUnity.Draw`；结算按映射交互键或按钮，经 J29 `Claim/Confirm`，写失败可重试。J30 仍需将 J28 `Controls.LocalAction`、房间返回选择与整体验收界面连通，并核实际焦点、按键、缩放和绘制。未接名册前本包无自动建房。
5. 未提交的预载可取消，缺图保留旧贴图；提交后仅按当前图补 `Arrived`。`Landing` 只变更落点一次；旧票、错席和旧 Revision 拒绝。北门快速确认若早于 `NearGate` 应答，限原票等当前入圈，换票、离圈或取消即清。客机 `Open/Retry` 经原票 `Seat.Send` 先锁本地，房主在双确认时重算并锁，首个 Battle 接管客机锁。离圈、取消或等待 15 秒清双方确认/投票并升 Epoch；非战斗新票释放等待锁。短断保留战斗锁和局号，首次重连延后 200 ms 给房主恢复监听；离开战斗释放后才领取，超时、关房、销毁均释放。解散后两人可各自从南栈桥返回。

## 复验与边界

工程根运行 `python -B -X utf8 .agents/plans/p4/next/J44/verify.py` 只读复核封存包。重跑用 `python -B -X utf8 .agents/plans/p4/next/J44/build.py`，再 `python -B -X utf8 .agents/plans/p4/next/J44/verify.py --run run-新目录名`。仅需重签时再给第二条加 `--seal`。运行依赖本机 Python、Git、.NET 8、既有 C# 9 Win64 编译引用和本地夹具。生成物只在 `.agents/tmp/p4-j44/`；没有 Unity 或 Player 进程。序号和局号随回环时序变化。

- [60 项依赖](evidence/inputs.sha256) 相对 `.agents/`，原 J26 五目录 2,165 项前后核验，E2 逐件比对，J29→G10 六项、J28 九项、J27 23 项和本包 25 项均对应实物。[联编副本](evidence/linked.sha256) 2,233 项 `a520e51b63a48ff3d1c516a170a44fe5aa896be4ab3a8d58e80fb937d3d56e28`，仅本包离线验证布局，不是 J30 最终候选。运行层 215 源 C# 9 通过，仅旧 M4Game [三条 CS0169](evidence/compile.txt)；[回放 144 源](evidence/compiled.sha256) 相对 `run-y7ys402i`。
- [结果](evidence/results.txt) 1,260 断言、[六房矩阵](evidence/matrix.csv)、[300 条逐席轨迹](evidence/trace.csv)。双剑、剑召、双召各一对 50 级角色，固定 `player0/build_a` 和 `player1/build_b`，第二房重读原档交换房主。两端分别 F3 和南街阵进大厅，Enter 准备，真实地图导航、碰撞、交互、预载与绘制调用。去程缺前景、单边载完取消、提交后丢抵达应答再断、抢门、长按、四侧门隔离。到埠 `(296/344,224)`，北院各自确认，断线恢复同局；每房先败退至 `(296/344,140)`，再双同意另开一局获胜。12 局、12 次短断恢复，实测开门和再战等待锁、取消及超时；另测两个角色席 14,999/15,000 ms 边界、重复不续期和首胜混队。
- 六次胜利各自通过 Z 确认，首次回镇 `(720,728)` 进交班页，换房主后 `(782,602)` 朝西，第二房两档与开局逐字节相同，重读各一份首胜记录。回程缺镇灯图两人留在北门外可重试。再入埠，客机持等待锁时房主退出三次、双端永久断线超时三次，双方解锁后经南栈桥独自回镇，不改存档。
- [模拟端](Checks/J44Probe.cs) 使用同进程 127.0.0.1 真 TCP 两端，地图按键、J22 练习占用标志、绘制与资源读取用 J43 离线边界。胜局用 `RaidPilot` 自动输入，挂接 J27 实战、J29 真账本和 G10 真锁。未验 Unity 画面、完整 J22 练习连接、实体双机、真人和发布。J30 最终包须由 J31/J45/G11 再验，不从本包推断。

**回退**：先撤 J30 对地图层的后加改动，再为 `apply.py` 加 `--reverse`；或丢弃隔离副本按原 J26 清单重建。`undo-8s4w8w57` 已实际正贴、拒绝重复、反贴验证 2,165 → 2,181 → 2,165 项完全一致。补丁保留两份 J26 源文件末行混合换行，勿改行尾。无新档案格式。不动根工程、上游包、正式档或共享记录，不提交。

token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接仅留于本独占目录。
