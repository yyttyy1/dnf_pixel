# J02 · 逐招观测与撞铃分流

只测只读基线 `.agents/tmp/p4-baseline-1226/source.zip` 中 `Assets/Campaign/Runtime`、`Assets/Data/Campaign.json`、原 routeqa 和 M4 输入夹具。核对外置 `sources.sha256` 指纹 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8`、2,562 个归档路径、实际提取的 131 项内容。每次读档、写锁、备份、改键、临时编译与 CSV 均在本包 `tmp/<run>/`，解压内容另存 `tmp/<run>-src/`。补丁只应用到 `tmp/<run>/build/`，不改快照。新版候选须重新锁输入并重新跑。

## 复跑

从项目根目录用 Python 3.10+、PowerShell 7.4+ 和 Git，逐条执行。每条先打印 run 名。默认不覆盖证据，`--save <新名字>` 可在本包 `evidence/` 保存 CSV、编译输入指纹与原始 CSV 摘要。`verify.py` 在每次运行末尾自动调用。**无 `--patch bell` 的验证要求准确复现已知双触发**，通过仅代表复现正确。

```powershell
python .agents/plans/p4/next/J02/run.py
python .agents/plans/p4/next/J02/run.py --quick
python .agents/plans/p4/next/J02/run.py --quick --patch bell
python .agents/plans/p4/next/J02/run.py --quick --patch bell --patch tempo
```

用后三次打印的 run 名依次替换 `BASE BELL BOTH`，执行 `python .agents/plans/p4/next/J02/compare.py BASE BELL BOTH`，会重建 `evidence/comparison.csv` 和 `sample-input.csv`。`quick` 固定各构筑的普通 AAA、桥 BBB、钟 AAA；完整矩阵采用全部 72 路。定向样例始终用自然流程在三条首章路线和后续各章 A/B 进入首领房时的合成档，重新读档、选择真实房间再测试；取该分路首次遇到的档，不重复计算上游组合。输入种子 20261224。

- `natural` 使用原 M4 `BattlePilot.Next` 和 `Matrix.Journey`，同一路径的等级、制作和装备沿用 `journey/report.json`。原 `Matrix` 是首章后才执行 `Prepare(C1-02/C1-03)`，因此首章三构筑的自然样本面板相同，不把它们算作三档装备。原版 `Matrix.cs` 的内外层变量 `c` 冲突会触发 CS0136；本包运行时只在生成稿改名，与 [matrix.patch](matrix.patch) 相同。
- `fast` 在原打法上尽早接 A，按可用的 G 刃风、H 天落、F 旋风优先使用已装备技能，不改血、冷却或阶段。它是一种快杀尝试，不保证所有构筑总用时更短。其余场景按 `guard/chase` 两档；首章 `chase` 通过正常制作装备暮铁长剑，`guard` 沿用旧剑，攻击倍率 3.0/2.5。C2–C4 用对应自然流程战前档，面板见 `rooms.csv`。
- [Scenarios.cs](Scenarios.cs) 定义 `idle` 原地至败、`retry` 同房 R 后逐招一致、`evade` 二相只走位避专招、`counter` 主动反制、`break` 破势打断、`cross` 跨半血后立即截样。C2 额外 `guard` 精挡；C1 额外 `edge/edgeR` 贴左/右墙对齐铃、`wall/wallR` 不对齐、`quake` 跳过铃后躲断阶震、`tower` 改 Q 重读后主动敲钟。C4 破势截的是汲能，不能截回刻；C3 干岸只免水伤，仍可能被扑中。`sample-stop` 表示测到指定状态就停，不能当胜利。
- [sample-input.csv](evidence/sample-input.csv) 保留 12 组代表输入，`first/count` 是 120 Hz 持续 tick、`key` 是每 tick 的模拟按键边沿（`None` 仅方向）、`x/y` 是左右及纵深轴。完整逐帧游程编码在每次 `tmp/<run>/input.csv`，可用 `outputs.sha256` 核对；指纹针对运行时原始换行，不针对另存后统一 LF 的交付表。`compile.sha256` 按所编译的文件内容和文件名排序，另含战役配置，避免把随机临时目录写进指纹。

## 读数口径

`run,mode,node,branch` 联合定位一场，`seq` 定位一招。`rooms.csv` 每场一行，`moves.csv` 每招一行，`summary.csv` 按场次汇总（不累加同场招数）。所有帧号从入房后首个战斗 tick = 1 起算，包含顿帧、受击停顿，0 表示未发生或无此环节。

| 字段 | 观测点 |
| --- | --- |
| first / track / warning / lock | 机制首次出现、实际开始移动跟随、预警事件、最终锁定。定点招不假造追踪帧；回刻先在封门时记脚位，封门生效才另发回刻预警。悬铃转相时先显示，硬直结束后才追踪。 |
| aim | 以脚底为准的 x/y。普通冲锋为方向/轴深；悬铃为铃坐标@方向/轴深；断阶震记裂缝 x 和首领深度；回刻为旧圈→青盘；潮印为实锁落点、全场汲能为锁定时玩家脚位。 |
| activation / check / lastCheck | `EnemyAttack` 起手事件、首次进入真实判定、最后一次实际判定。冲锋逐段扫描，首领贴墙对齐可能先被铃截住。普通范围预警结束后下一推进 tick 才判定；深庭可以同 tick。测试副本在判定入口仅加观测调用，不写战斗状态。 |
| response / action / counter / result | 判定时姿态/位置、受击事件位置、取消响应，及真实反制事件帧和最终结果。`no-hit` 包含未命中和免伤；不能据此宣称精挡。输入首次动作查 `input.csv`。`wall+bell` 专指同一招同时出现两种事件。 |
| end / cancel | 恢复、反制硬直结束或下一段接管；提前收束时记 `phase-change/boss-death/player-death/break/tower-bell/sample-stop`。已判定但恢复中被击杀时，保留判定同时注明结束原因。 |

`ordinaryP2` 为非专招且非断阶震的二相招数；`specialP2` 用 `bell/vent/stamp/echo` 单独识别悬铃冲锋、泄压、潮印、回刻，分别检查专招的预警、判定和反制。`gate_wall_charge` 只按悬铃状态识别，`gate_slam` 区分断阶震与普通砸地；潮印与普通汲能共用 `rift_reflux`，以 `RiftStamp` 区分。深庭封门与回刻分别记行。`summary.csv` 的 `specialChecked` 意味着进入判定，命中、躲开或反制另见逐招结果。`phaseTicks` 与旧 `phase2AliveTicks` 按 tick 前存活状态对账，绝不将状态出现当作玩家看见、看懂。

## 接入和撤回

1. J07 在独占候选根目录检查并应用 [bell.patch](bell.patch) 至 `Assets/Campaign/Runtime/Features/boss1/GateBellFight.cs`。原本距墙小于冲锋行程就令铃等于墙，`EnemyBrain` 会先结算真墙，下一 tick `StepBoss1` 再读 `ChargeHitWall` 补发撞铃。现将可达墙前的铃内移至多 16 px，单 tick 最大位移约 5.17 px，已贴墙时以首领当前位置截停；撞铃只在冲锋生效阶段判定，绝不消费已经结算的撞墙状态。保留未对齐路线、主动钟和隐藏收益规则。
2. 可选 [tempo.patch](tempo.patch) 只将首次追踪段 820→480 ms，保留转相原有 900 ms 硬直、锁定后 720 ms 红线、后续追踪时长与破势权限。目的是提前露出锁线；快杀仍可跳过判定。两改动可分别撤回，合用时依次反向应用 `git apply -R` 的 tempo、bell。无存档迁移，也不会追扣已存的救援。`matrix.patch` 仅供旧回放工具维护者用，测试 C# 和脚本不进入正式 Assets。
3. 复核 J07 实际接入版本的相同输入；需要录像确认红线与脚底可读性、HUD 遮挡、实际低帧率、静音、改键和人手操作。此包没有启动 Unity、Player 或读写用户档。
