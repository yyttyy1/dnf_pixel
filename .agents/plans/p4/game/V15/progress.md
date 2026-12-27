# V15 · 双影馆演武 · 2026-12-27 上海

交龙和 `game_join15`。`D:/dnf`，`master`（核验时 `23da8d14`），未写 Git、根工程、共享记录、单机包和真实玩家档。**取修正版 `.agents/tmp/p4-game-v15/Fix/Project`**，[清单](Fix/candidate.sha256) 1,915 件，SHA-256 `b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253`。从 V14 `b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421` 的 1,836 件改 22、新增 79，无删除。[增量清单](Fix/delta.sha256) · [完整增量](Fix/overlay.zip) · [C# 代码差分](Fix/changes.patch) · [证据](evidence.sha256) `0d36138d2680b5bf973df33403d950d5c81db6ac9124f420834b82f63e3a6be6`（相对本目录）。

**已使用初稿的合流方**：`.agents/tmp/p4-game-v15/Project` 及本目录顶层四份候选/增量文件仍为 `c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3`，仅用于兼容试验。在独立副本上应用 [单文件修正](Fix/fix.patch)，核对 `Assets/Campaign/Runtime/MirrorPairEntry.cs` 为 `c0808924c941c84c564ba17d9544b72cb042911040d25b4e9ffd521b737bb5c0`。旧版 P86 模拟面板不含 P87 回看；装入实面板后，客席中退、房主独自第 1,279 拍按 X 击败摹影匠会[误开回看，Z 变播放](Fix/counterexample.txt)。首次进入领取或结果页现调用既有 `Fence()`，隔开战斗按键。互换房主均验证 `X → review=False, badge=False`，松键再 `Z → badge=True`，离队者无奖；主动打开回看、换席、翻拍和播放仍可用，回看中不消费凭据。

## 玩法与合流

双职均可在暮铃镇道场分练留位、折返、破屏；回响开放后从南街阵到候钟埠摆渡牌选「双影馆」。完整演武诱导摹影匠取样、走出锁定线，拨镜折返后靠近普攻；单人可独立完成，两席可轮换。按角色只给一次「双影」名牌；练习、战败、离队无奖励，未增加主线、护石或远征资格。结果页普攻回看，左右单拍、上下跳 120 拍、追斩/破势前后事件、回风守切 ¼ 速、交互播停、跳跃换席、暂停关闭。镜馆按输入与权威事件记轨，不虚构职业技能段。

- [预制来源](prep.sha256) 与 [验证输入](inputs.sha256) 路径相对 `.agents/`。对照 P88 `V14 → V15-Archives` 选 P85/P86/P87 的真实增改，取 P108 `final` 对应原件；不重复装 P89/P90。保留灯会 `DiscoverSailings(true)`、合奏禁区提示、J34 目录提示和音频设备状态。`M4Game` 的 `UpgradeAdventures`、`MarkFirstCampaign`、`SideStore` 和 `ArchiveFence.ReaderVersion` 全为 15。
- 保留 V14 的远征 `0.9-J30`，未叠 P79/P81。镜馆独立招呼、双席同步、`Expedition/mirror` 原票、`.side.pending` 待领和读盘核票分离。**双人发布入口仍默认关闭**；演武测试只在私有驱动明确打开。下一步由 `game_join15` 处理 Party 等并行模块与同名大厅、组队、HUD、协议接口，再对合流后新清单复验。此处的验证不转记到其他清单，不启动正式护石。

## 复建与复验

根目录执行，Python 3.12+、.NET 8、原离线托管引用。`join.py` 只需现有 V14 和本包；`--from-prep` 另需 P88 与 P108 本地输入。每次在 `.agents/tmp/p4-game-v15/` 下新建子目录。`check.py` 默认读取保留的 `Fix/Project`，新还原路径用 `--project <新副本/Project>`。`--counterexample` 单独使用原稿，预期捕获误开回看。三种复建已分别在 `build-w9ron8xp`、`build-xys479j8`、`fix-3u5v_arv` 得到相同修正版清单。

```powershell
python -B -X utf8 .agents/plans/p4/game/V15/join.py --fixed
python -B -X utf8 .agents/plans/p4/game/V15/join.py --fixed --from-prep
python -B -X utf8 .agents/plans/p4/game/V15/fix.py
python -B -X utf8 .agents/plans/p4/game/V15/check.py
python -B -X utf8 .agents/plans/p4/game/V15/check.py --counterexample
```

[同版结果](Fix/checks.txt) 来自 `retest/` 按阶段执行（旧远征驱动用 `raid2`，初稿复现另在 `first/counterexample`）。C# 9 非开发 NET_STANDARD_2_1 的 320 份原战役源联编通过，仅原有 3 项 `M4Game` CS0169。978 个 GUID 唯一、三图音效注册通过。运行用 .NET 8 合成档，以托管记录器替代设备输入、绘图和声音；[大厅夹具](PairHost.cs) 从大厅状态开始，贴实际双人入口方法、真实菜单、J44 预载与 P87 回看。未启动 Unity/Player，未做真人、硬件、实体双机或发布验收。

- [单人 252/252](Fix/solo.tsv)：双职早期道场、三练、摆渡牌、缺图返埠、失焦、失败重试、889 拍完整演武、写锁待存、重领和重开。仅增加本席名牌，练习及重过存档不变。[大厅 11/11](Fix/lobby.txt)：两类房间错连、房主退出、断线重连、待领时再断、换房主拒领、原席补领、离队接手及回镇。
- [30 组同机 TCP](Fix/pairs.csv)：剑剑、剑召、召召 × 互换房主 × 常态、120 ms、抖动、短断、反复进出。30 败、42 胜、18 次短断，84 次折返及破屏。[156 轨](Fix/review.csv) 全零缺拍，305,393 次断言，最大快照 4,988 字节；重跑比较双方采纳输入及轨迹约束，网络时序可变。另验长断缺拍可见。[旧团本](Fix/raid.csv) P19 驱动按 J28 `GuestBuildGate` 适配，剑召一组战败重试、六阶段胜利、三次断线、首胜确认和回镇通过。
- [双职来源索引](Fix/origins.csv) 45 行、[事件](Fix/events.csv) 145 行、[对照](Fix/results.csv) 16 例 1,537 拍，与 P50 原件逐字节相同。技能段、手令、伙伴归属仅供观察。[合奏](Fix/chorus.csv) 626 行与 P108 一致：雾渡双路小怪和艄公实战及重试、灯会两序与镜馆完整和三练的输入隔离。[手记](Fix/journal.txt) P90 的 2,272+778 项相符，含模拟航线；另验三种行程起步、五门和南阵往返、断路与坏掩码。未在此重跑 V14 全套巡灯战斗。
- [旧档](Archive.cs)：回退 V14 代码生成两席 50 级三槽、J 改键、雾帆、纸鸢、节装与另一席待领。写锁拒绝后升级、解锁补领、双影仅一次；V14 旧读取器拒绝新版克隆，读回完整迁前备份。P89 六套合成夹具另验 V11–V14 直升、V15 与 Jump15 重开和过期写入阻止。`retest/rollback/Project` 逐件还原 V14，退版时保留新版档、凭据和待领，另用完整匹配的 `CampaignProfile.before-v15-<GUID>` 独立副本，不用 `.partial`。

本页兼独占范围阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
