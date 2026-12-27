# V13 · 雾渡夜航 · 2026-12-27 上海

`D:/dnf`，`master@0ae590cf`。已交龙，只读独立开发副本 `.agents/tmp/p4-game-v13/Project`，[父清单](candidate.sha256) 1,769 件，SHA-256 `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`。以 `game_v12` 确认的 `.agents/tmp/p4-game-v12/Project` 1,651 件 `a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236` 为唯一基线。[增量](delta.sha256) 改 25、新增 118，无删除；[代码差分](changes.patch) 供审阅，完整增量含音效、图形、掩码及 meta 在 [overlay.zip](overlay.zip)。[证据清单](evidence.sha256) SHA-256 `d3829ccff0fd1103a6948967ecc8f8f5c3b7d114fd7385abbd9a029ccc455d0c`。

四章开放回响后，单人经南街阵到候钟埠，在东北侧摆渡牌（408,164）确认前往。西侧缆桥打缆爪蟹取短闪，东侧苇滩打罩灯蛾取长照。到北栈桥下试灯，登船挑战两相逆桨艄公。战败重试当前房间，暂停可返埠，另开航程可换路线。首航按角色收录「雾帆」插页并点亮暮铃镇渡口航灯。看过牌后可从手记追踪航线，完成后转到已完成分类；手记本身不发纪念。航程不增加主线前置条件。

## 复建与衔接

根目录使用 Python 3.12+；复验另需 .NET 8、原离线托管引用、P83/P98/P108 回放源和 V11/V12 输入。[join.py](join.py) 默认只读 V12 和本包，从空目录还原相同指纹；加 `--from-prep` 复核 [输入](inputs.sha256)，取 P88 `close/objects.zip` 中 `V12-Modes → V13` 的 P56/57/72/83 差分，叠 P89 迁档保护、P90 手记和 P108 合奏，输出至 `.agents/tmp/p4-game-v13/build-*/Project`。已核预制合成与独立增量复建清单相同。代码差分单独在回退副本通过 `git apply --no-index --check`，使用时应取完整包。

```powershell
python -B -X utf8 .agents/plans/p4/game/V13/join.py
python -B -X utf8 .agents/plans/p4/game/V13/check.py --project .agents/tmp/p4-game-v13/Project
```

`--project` 可改为上一步新副本路径。后续 V14 取完整独立副本，不重复装公共层；同步 `M4Game` 的 `UpgradeAdventures`、`MarkFirstCampaign`、`SideStore` 和 `ArchiveFence.ReaderVersion` 四处 13 → 14。灯会委托 `Begin()` 成功后接 `DiscoverSailings(true)`；本版仅注册 `FerryBoard.Mist`。保留了 J34 的用户目录、恢复和远征回执、销毁预警贴图处理，V11 四精英及 V12 技能页、槽位、改键、单人合奏。合奏用每趟配装快照；灯、信号与断缆仍需手动。

## 实测

[check.py](check.py) 各阶段在同指纹的 `build-b963rbix/Project` 和 `Project` 分步运行，原始输出在 `.agents/tmp/p4-game-v13/first/`。[结果](checks.txt)：非开发 NET_STANDARD_2_1、C# 9 战役原源 285 份通过，仅 `M4Game` 原有三条 CS0169；903 个资源 GUID 唯一，21 个雾渡音效。回放使用 .NET 8 合成档，以托管输入、图集加载边界和界面记录器替代设备，无注入战果。

- [16 组](matrix.csv)：剑士/召唤师 × 缆桥/苇滩 × 原配/换招 × 用/不用信号，8 席均过两路，93,339 次断言。胜利轮首战 32,780 拍，首领 135,595 拍，手动信号 91 次；首航 8 次、另路点灯 0 次。P83 CSV 逐字节一致。[扩展回放](Voyage.cs) 验未发现隐藏、开牌取消、跨镇追踪与取消、完成清理、锁主档重开补领、切席复读。另验缺图回镇、五门及南阵、失败换房和撤回。请求文件本身被锁只能在原进程重试，已落请求才可跨进程恢复。
- [合奏回放](chorus.csv) 626 行，P108 CSV 逐字节一致；两路小怪各 551 / 598 拍，首领各 5,327 拍，实扣一次、失焦清理、互动优先、三变招和原招、手记与技能页切换、四精英撤离、回响/试炼/道场停用通过。仅复用 P108 的本版场景。
- [旧档迁入](Import.cs)：用回退 V12 生成两席 50 级档及 J 改键，导入中文用户目录，锁写拒绝后解锁成功、重开不合并、未来版本拒写、新号首次建档。安装目录原件和迁前副本逐件相符。回退工程 `.agents/tmp/p4-game-v13/first/rollback/Project` 1,651 件逐项等于 V12；其独立读取器重开 8 份迁前副本，角色和三槽逐一相符。退版保留 V13 现场，换回 V12 与匹配的完整 `<档目录>.before-v13-<GUID>` 独立副本，不用 `.partial`，勿让无版本保护的 V12 直接打开 V13 档。

仅开发联编和离线回放。未运行 Unity/Player、真人、设备音画、实体联机或发布验收，未写真实档、根工程或其他包，未提交。本文件兼独占范围内阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
