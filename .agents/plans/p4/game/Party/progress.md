# Party · V13 双人远征 · 2026-12-27 上海

`D:/dnf`，`master@cc5f7a28`。交龙的独立候选 `.agents/tmp/p4-game-party/Project` 已冻结，[清单](candidate.sha256) 1,773 件，SHA-256 `32071e6de68dbda4d1e0a368cca98afc69379005d91590c3208eafe87663291c`。唯一父本 [V13](../V13/candidate.sha256) 1,769 件 `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`。完整[增量包](overlay.zip) `951864c22d3ce6ffa904a497c3fda8042eb291cfbc4893966859a7fceb3b6ccd`，对应[差分清单](delta.sha256) 12 改、4 新、0 删，含两份 meta；[补丁](changes.patch) 是同一增量，两种方式任选一种。10 件[证据清单](evidence.sha256) `a6057818a6420b8af40e695efb81ec2ffcc3882bdda372fb0fd6852ba7525790`。

只取 P79 的 10 件和 P81 的 7 件，后者覆盖唯一重叠的 `ExpeditionForms.cs`；用 P78 对照原 12 件，按两份预制哈希从 P88 `V12-Modes` 的对象库读取。唯一再改动是 `ExpeditionForms.Version = "1.3-party-1"`，贯穿正式大厅、E2 和规则摘要。保留房间、固定席角色、Campaign.json 原始数据、CampaignTables.cs 指纹。装配保留每人三槽原位置与空槽；客户端只上送按键位元 21–23，房主从入场锁定构筑解析。开核后启用剑士挑星、远岫和召唤师六手令；剑士旧四招仍显示停用。单人和双剑练习不获得组队手令。未引入新存档字段、奖励或合奏键。

## 合并点

只在新合流副本使用本包。先核对 [V13 父清单](../V13/candidate.sha256) 中对应的 12 项和新增 4 项无占用，再叠包。实际比对 [HubJoin](../HubJoin/delta.sha256) 84 项 `e3dcff70…`、[ExchangeJoin](../ExchangeJoin/progress.md) `join-mq9cs6i2` 11 项 `4d834ea0…`、[V14](../V14/delta.sha256) 76 项 `0062a280…`，与本包路径交集均为空。仅静态核对，未把其他分支装入本副本。

- 双人远征保留 `QuayPanel.ExpeditionLobby/ExpeditionPanel` 的正式入口、本席改键和 `RaidHudAdapter.Project` 的槽位提示。大厅改版应保留 `BeginExpedition`、`StopExpedition`、`ReturnExpedition` 和 `HasCarry`；`LobbyConnect` 仍为练习。`ExpeditionHall` 只借用 `LobbySession.LabelValid`，正式连接由 `DuskHall1` 名册移交 `ExpeditionLink.Adopt`，不转交 `LobbySession` 的 `M|1|` 或 `L|1|` 分流。不同页面各自持有、轮询和释放连接，不能复用正在战斗或重连的远征席位。
- `ExpeditionSession.Start` 保留按固定席传入的完整锁槽，再生成仅供输入的可用槽。`ExpeditionSeat` 客席先验双方构筑、再验每帧职业、槽序和手令归属。断线沿用原局、原席与原计时，恢复后需放键和重新到场。后续版本统一更新 `ExpeditionForms.Version`，如变更 `CampaignTables.cs` 同步更新 `ExpeditionSeat.Tables`，两端同版重验；不要覆盖 `ExpeditionSettlement`、迁档栅栏及雾渡、合奏、手记和大厅以外的功能。

## 实测与复建

运行根目录命令 `python -B -X utf8 .agents/plans/p4/game/Party/join.py` 在专属新目录复建；加 `--from-prep` 按[输入清单](inputs.sha256)重新取预制。`python -B -X utf8 .agents/plans/p4/game/Party/check.py` 复验默认冻结候选，或指定 `--project .agents/tmp/p4-game-party/restore/Project`。依赖现有 .NET 8、离线托管引用、V11 编译参数及 V13/P81 的驱动。实际按阶段运行，原始文件位于 `.agents/tmp/p4-game-party/`：

- `first/production`：C# 9、NET_STANDARD_2_1、非开发条件，287 份运行源通过；两组 TCP 驱动分别 292 / 294 源，均只有原有 M4Game 三条 CS0169。905 个资源 GUID 唯一。仅测试程序集替换物理键盘采样，双端均为同进程内独立角色目录、输入路由和真实 `127.0.0.1` TCP 连接。
- `first/` [P81 原回放](orders.txt) 输出与预制逐字节一致。双职各 229 种布局 × 8 掩码，合计 3,664 组；六手令逐槽共 18 次实扣。双召同号伙伴按席记账，停手战败重试清状态，版本、表、席、角色、章节五类握手拒绝；折返与踏垒各换房主并覆盖超时，共六次重连通关，原契约、余量、扣蓝和贡献保持，按住不重放。剑召、双召未学新技原配换房主共四组通关。
- `formal-2enhjhxp/party/` [正式大厅](formal.txt)：用 V13 原大厅更名为测试类，双向与新版握手均在建席前拒绝。新版双剑、未学两招的旧配双剑各换房主，共四场通关。新配重绑 U，走到攻击范围后挑星/远岫第 12/23 拍命中，分别记 12/20；各自动恢复客席一次，冷却递减、只扣一次。原配零新招。跨席认领拒绝，重复认领不再发奖，双方首胜、返镇、重开角色和三槽一致。旧配均为合成角色，非旧程序混联。
- `restore/Project` 由包复建，1,773 件同指纹；`restore/rollback/Project` 剔除 4 个新增项、从 V13 还原 12 份原件，1,769 件逐项等于 V13，补丁在该副本通过 `git apply --no-index --check`。回退时退出两端同换 V13，保留原角色目录和已落盘战果；不跨版重连。V13 其余资源和代码由清单核对，本轮未重跑全部支线。

未启 Unity、Player、外网、实体双机或真人验收。未改根工程、上游、寄售、其他分支、单机包或用户档，未写 Git。本文件兼独占阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
