# J27 · 抹平者六阶段、逐席贡献与同帧 HUD

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。**第 12 批独立增量已复验，交 J30。** [J27.patch](J27.patch) SHA-256 `98435d3bf4eae8c1600d4b6d0fe16bf173b01ade07cffcee9ec22209c60fb03e`，保留 p13 原交付字节。接手后修正 [Joined.cs](Checks/Joined.cs) 的空中救援计时，并让回环直接使用 P19 的 `ExpeditionJson<ExpeditionView>` 和 `FromGuest`。只在本包及 `.agents/tmp/p4-j27/` 写入。

## 同版复验

根目录运行 `python -B -X utf8 .agents/plans/p4/next/J27/run.py`。每次在私有临时区新建目录；签出批次 `run-4osns2hs`。使用本机 Python、Pillow、微软雅黑、Git、.NET 8 和现有 C# 9 编译引用。未启动 Unity 或 Player。

- [J26](../J26/progress.md) 五目录清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，逐项核对 2,165 文件。P13–19 在隔离目录保留原相邻路径，先应用一次 [Seats.patch](../../prep/P19/SeatCheck/Seats.patch) 并核固定席输入。J27 在 J26 上[仅改 23 项](changes.sha256)：新增 `Runtime/Eraser/` 十份 C# 及十一份 meta，另改 `SoloTrial/TrialCaster.cs`、`TrialPlayer.cs`。733 个 GUID 无重复、无孤立 meta。反贴后逐字节恢复 2,165 项，再贴回 [2,186 项](evidence/candidate.sha256) `afe2083301c4cff06f507decd71b23e415fb57ae3cae11b885695b74d8d89d33`。这是独立增量清单，不含外部 E2 依赖。
- [218 项输入](evidence/inputs.sha256) `bffd9e3d214d2622966aee02ea7ab7ff319cad74956d562a8b739c5911c6a36d`。[编译与用例日志](evidence/result.txt)：C# 9 Win64 库 194 源（含固定席 P14 E2），.NET 8 验证 213 源（含 P15/16/17/19 原运行层），仅已有 `M4Game` 三项 CS0169。P13 [24 路、144 个阶段记录](evidence/runs.csv) 与原证据逐字节相同，239 断言通过，包括末拍、末帧打核、过量伤害、同帧打断、宠物不能代打、错钟、倒地、救援中断、失败重试。
- [30 路矩阵](evidence/matrix.csv)：50 级合成档，双职各 A/B/C 单人共 6 路；双剑、剑召、召剑、双召 × 两席分别任房主 × AB/BC/CA 共 24 路 `127.0.0.1` TCP。入场锁定后 HP/MP 100、攻击倍率 1、防御 0。全通过六阶段（`seen=63`），每席换岗两次、核心输出为正。P19 客机按合成票核本席、房间及局号并读取快照，终帧状态、时间和事件一致，最大样本 1,838 字节。
- [998 条贡献](evidence/credits.csv) 逐帧逐席与累计值对账：拍点 120、打断 53、换岗 108、精挡或格挡 29、夹击 302、核心输出 386。198 条事件出现在切段帧，均记入原阶段。救援另测：剑士第 881 帧倒地，召唤师第 931 帧落地，原用例把空中 50 帧误计为救援。落地后连续 119 帧无事件，第 120 帧（1,051）恢复 60 HP，席 1 独得 `Save`，P19 序列化往返相同，改动导出数组不污染原状态，第 121 帧不重记。`Rescue` 切段分支显式传原阶段；本次实际救起在倒流阶段内，未触发救起与切段同帧。
- 76,209 次本地 HUD 核对（权威帧逐席投影和客机最终收帧，非客机每帧都收到网络包）。P18 静音 2,441 次、80,164 个文字框，覆盖改键、断线、松键、失败重试。[30 张离线栅格图](evidence/geometry.csv) 字形框无越界重叠，最小字号 10 px。示例：1 任房主时[席 0 客机](evidence/hud-fixed-1-0.png)和[席 1 房主](evidence/hud-fixed-1-1.png)、[救援](evidence/hud-rescue.png)、[窄屏](evidence/hud-narrow.png)、[断线](evidence/hud-reconnect.png)。

[封存清单](evidence/manifest.sha256) 相对 J27 目录，41 项，SHA-256 `a9b0d43a86a4fcbf5c1a88e79297df26851b053e8cf21c26295915bc07e842fb`。排除清单自身与本说明。回环时序可波动。

## J30 接入与回退

1. 在 J26 **另建的合流副本**先装 J28 E2，再从该副本根执行 `git apply --no-index --check D:/dnf/.agents/plans/p4/next/J27/J27.patch`，无冲突后去掉 `--check` 执行，按 `changes.sha256` 核 23 项。J27 已含 P13 钩子和 P18 固定席适配，不另复制 P13、P18，不再贴 `TrialHooks.patch` 或 `Seats.patch`。P19 共享代码另从应用过一次 Seats 的原目录取，再按派工单合 J29、G10、J44。`Driver.patch`、Checks、验证替身均不入游戏。
2. 仅房主或离线单人用锁定的角色序 `jobs/builds` 建 `EraserRaid`，120 Hz 调一次 `Step`，取一次 `Snapshot()`。E2 已按角色顺序回调，不再交换。统一用 `CampaignTables.Cues`。在根 OnGUI 的缩放组外用 `RaidHudUnity.Draw(sample, router, font, link)`，单人不传 link；本席用 `LocalSeat`，房主提示由 `HostSeat` 决定。客机读 `ExpeditionView.FromGuest(link)?.Battle`，无样本时等同步，不自行推进。断开用 `ClearSeat` 清对应席输入，双人重试等双方确认。
3. `Events` 仅对应本帧，按 `Step` 归属来源、`Seat` 归属角色。跨快照展示读 `Seats` 累计，别把重复终帧或稀疏事件当结算凭据。正式胜局交 J29；练习沿用原入口。本包用 `RaidPilot` 产生按键和合成票；J30 真实入口、换图、结算和回程待联验，实体双机、真人与实机画面待验。
4. 回退时先撤依赖 J27 的入口和适配，在原应用位置执行 `git apply --no-index -R D:/dnf/.agents/plans/p4/next/J27/J27.patch`。需整体回到 J26 时丢弃合流副本并按原五目录清单重建。无档案格式迁移。

token 用量或压缩阈值不可读取，无法精确判断 90%；本阶段交接仅留授权独占目录。
