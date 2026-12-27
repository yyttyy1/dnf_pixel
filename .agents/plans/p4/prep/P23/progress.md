# P23 · v1.1 C2 剑士选招 · 2026-12-26 上海

**独立开发包通过离线复验。** `D:/dnf`，`master@0ae590c`，只写本包及 `.agents/tmp/p4-prep-p23/`。C1 完成后再对同版接入；本包不开放正式入口，不涉及正式档，未提交。P19 仅取已封存的固定房主快照，换房主另由 P19 负责。

## 复验

在 `D:/dnf` 执行，依赖本机 Python、Git、Node、.NET 8 和已有 Windows64 离线 C# 引用。每次新建私有目录，以合成档跑实际逻辑。第二条是独立可选项，仅用 `127.0.0.1`。默认核对证据，显式 `--record` 才重签本包记录；若主包变更，需先复核下游再依序重签两份。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P23/check.py
python -B -X utf8 .agents/plans/p4/prep/P23/raid_check.py
```

- [主证据](evidence.sha256) SHA-256 `90e876de7e5d6a4c6e8d0837faf061dc9c76e30b07bd162abd3630e0df9d6c9c`，`run-qw5kpvb1` 封存、`run-g25b76v0` 默认复跑一致。[战役与试招](sword.txt) 19,584、[J25 召唤回归](summoner.txt) 277、[单人](solo.txt) 17,176 断言通过。单人原招、挑星、远岫各走完六段，耗时分别为 2111、2111、2031 拍；胜利未确认前文件未变。单人前置权益用合成档准备，不等于从新档玩完整四章。
- [可选回环](raid.txt) SHA-256 `6e7fadecf75237d494c90b534a12350066386d9865610298e5c4932171f43486`，`raid-x3rcugsd` 封存、`raid-hpk8d26x` 默认复跑一致。Windows64 C#9 运行层 191 源、.NET 8 含驱动 198 源合编通过，仅已有 M4Game 三处 CS0169。剑剑、剑召、召剑、旧规则剑剑 **4/4** 完成集结、故意失败、重试、六段、结算、返镇、重读。双剑在客席远岫命中后断开并同局重连，保留耗蓝、贡献及单次命中，冷却继续；旧规则两招均未触发。原始 `inputs.sha256`、`trace.csv`、`matrix.csv` 和编译日志在该次私有目录，证据只比较稳定结果。

## 应用顺序与接口

1. [check.py](check.py) 固定 J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 与 J25 预览 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`，按 [inputs.sha256](inputs.sha256) 校验实际使用的战役、角色、表、导出器及验证输入。`stage(case)` 后 `configure(case)` 套 [SwordForms.patch](SwordForms.patch)，复制 `Runtime/*.cs*` 到 `Assets/Campaign/Runtime/Combat/`，运行 `node Tools/export-campaign.mjs`、`--verify` 及 `--tables --verify`。只增加两招、六动画和两个解锁，原表导出内容其余不变。
2. 道场原十招保留，从“战役试招”开独立木偶，临时 F/G 走 `SwordDrillView` → `BattleSimulation`，不用成长档。战役剑士 Lv15/30（9035/34886 XP）解锁、F/G/H 六选三，仅手装，已过级旧档由明确的“补学并装到”事务完成，读档不写入；写锁、过期对话和重复槽失败不覆盖原配招。召唤投影移除两新行后再追加指令，原索引 8/17/20 保持。`SwordRoomSeat.Step` 是战役房主按键适配，拒绝跳拍、重拍、越界槽掩码及客户端招式 ID。
3. 叠加 [SoloCore.patch](SoloCore.patch) 接单人试炼，仅第六段留痕开核可用入场快照内两招，不能替代倒流打断。P13 存在时先套 `TrialHooks.patch`；`TrialPlayer` 新参数有默认值。装备页、按键提示收排为六行，试炼 HUD 只提示可用的新槽。
4. 可选远征由 [raid_check.py](raid_check.py) 读取 `.agents/tmp/p4-prep-p19/run-bq8wfms9/inputs.sha256`（`d5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9`），逐项校验并复制该快照含 J22 `LanPeer.cs`、P13–19、试炼钩子、P18 适配与离线工具。继上步套 [RaidCore.patch](RaidCore.patch)，两端规则号 `raid-v1.1-sword-core-1` 才将 P16 冻结槽传至 P13，P19 按槽位掩码解码。`RaidSeat` 输出招式、段进度、冷却及接触次数。[RaidDriver.patch](RaidDriver.patch) 和 [RaidCheck.cs](RaidCheck.cs) 只给封存驱动用；验证源码、合成档均不进游戏。新席位版必须按同版接口移植并重验，禁止直接覆盖 P19。

| 技能 / 道场行 | 出击 / 总长 | 前方范围，纵深 ±32 | 耗蓝 / 基础伤害 / CD | 命中 / 基础面板命中后可再用拍 |
|---|---|---|---|---|
| `swordsman_star_lift` 挑星 `[2]` | 100 / 400 ms | 0–113 | 18 / 12 / 3 秒 | 12 / 363 |
| `swordsman_far_arc` 远岫 `[5]` | 185 / 485 ms | 0–185 | 30 / 20 / 5.5 秒 | 23 / 663 |

[逐拍结果](ticks.csv) 自施放拍起计 1，含 25 ms 命中顿帧。挑星截可打断前摇，短浮空 700 ms 不续挑；远岫锁向，推离 48 并夹紧边界。霸体只受伤，盾面与未破镜无位移。P28 按 `CombatEvent.Detail` 映射 `StarLift/FarArc`，挑星不冒充 `Break` 或鸮，不触发引潮贝的专用打断。P32 读取 `SwordForms.Row`、实际段进度和 `TrialGate.FormId`，命中拍 12/23；同版由 P32 接 J51 动作层，替换本包现有 A/X 临时展示。两下游本次为接口对照，未代跑其完整验收。

## 回退与待验

停用可选远征可回原规则号。完整回退在隔离副本逆序撤 `RaidDriver`（测试）、`RaidCore`、`SoloCore`、`SwordForms`，排除本包新增源与 meta，保留原 P13 钩子、P19 及 J22，重导配置。脚本已实际逆套，恢复 `BattleHeroPose.cs` 原 CRLF 后 **227 文件哈希逐项相符**。开发只用独立合成档；正式回退应恢复原版程序和对应迁前档，旧程序不可覆写已含新技能 ID 的档案。

同版 C1/V11、P19 换房主、延迟抖动矩阵、P28 四精英整合、P32 分层实机、长键排版、双机与真人手感待验。未启动 Unity 或 Player。token 用量或压缩阈值不可读取，无法精确判断 90%；本包为独占阶段记录。
