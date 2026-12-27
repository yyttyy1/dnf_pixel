# P75 · G12 迁档、远征凭据与结局核账

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。离线工具，不进游戏工程。J34 接收用 [P74](../P74/progress.md) `joined`（含握手时 F1 修复）；`export` 供 P77 等沿用原始对照，不能代替修复版。两版均从 J30 五目录清单 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` 经 P74 生成。本包不合入任何游戏源码或配置。

**两版隔离预验均通过**，候选前后逐项相同。两份候选之间仅 `Adventure/QuayWorld.cs` 不同；[十项输出清单](joined/reports.sha256) 和 [原版对照](export/reports.sha256) 字节相同，摘要 `2c69ee7c696a8c6190043af452630b1405a6f78579f97182da31ddc050d5f888`。仅原有三个 M4Game 字段 CS0169。以下为分版数据，不相加。

| 预验 | 运行目录 | prepared 清单 SHA-256 | 证据清单 SHA-256 |
|---|---|---|---|
| [joined](joined/summary.json) | `audit-f8xk1un0` | `bcab5d75b997bbcf0cb12dccadd1b7bf1ab251834c728399897b637030a79f88` | [5c7bfc417ba78d957d43df197b39d2e67305cee716672cb8438cdc9e50c44b55](joined/evidence.sha256) |
| [export](export/summary.json) | `audit-lpwnevaz` | `4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048` | [7e69af5a80871df9d4a6c977362f3a3a49334f25a48ee997c1263b7b50606b39](export/evidence.sha256) |

根目录执行 [run.py](run.py)，Python 3.13、.NET 8、Unity 2022.3.62f3 本机托管引用。已有副本时按下列任一命令复验，`--project` 指向 `.agents/tmp/` 内的 `prepared/Project`，相邻清单 `candidate.sha256` 必须匹配。只传目录则按摘要自动选版。省略目录时调用 `P74/prepare.py --out <本次新目录>/build`，默认附 `--fix-join`，显式 `--baseline export` 才用未修复版。不会打开玩家目录。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P75/run.py --baseline joined --project .agents/tmp/p4-prep-p74/joined/prepared/Project
python -B -X utf8 .agents/plans/p4/prep/P75/run.py --baseline export --project .agents/tmp/p4-prep-p74/export/prepared/Project
```

运行时只向 `.agents/tmp/p4-prep-p75/audit-*/` 新目录写入。`before.sha256` 和 `after.sha256` 锁住 1,488 个候选文件；[输入清单](joined/inputs.sha256) 中 `candidate.sha256` 即所用项目父清单，`offline/` 是 P37 在本次副本内改过路径保护的 Journey 和物理键盘适配器，其他路径相对 `.agents/`。四个子目录 `p21/p37/g09/p75` 各自编译一份 220 文件的项目运行源及当组夹具；G09 编译器输出固定写 `+ 2 fixture files`，真实数分别为 2、4、3、3。仅 P37 替换物理键盘，仍走原输入路由，`CampaignDataFolder` 用 P74 已集成版。默认复核归档输出，`--record` 仅供首次建证，目标目录已存在就失败。实际将 `export` 强指为 `joined` 在编译前被拒绝。

## 核账范围与失败定位

- [P21](../P21/progress.md)：重建 v2–5 全部 33 组，按 CSV 独立计算费用、抵扣与余量，441 笔和无锁重放 92 笔。`p21/cases.csv`、`ledger.csv` 对原件逐字节比较。炉 0/+1/+2/+3 包括多武器、空库存、待免费收锤、空与满图样；主档坏时取同席备份，原件和损坏字节保留。
- [P37](../P37/progress.md)：双职普通/桥/钟六路实际按键，10/20/35/50 四章；102 组含升级、主线断点、未领、勘察补打与回响，另验 12 次交付换席、6 次主备双损、6 次新版档拒写。`p37/cases.csv`、`samples.zip` 对原件逐字节比较；逐步记录在 `p37/actual.jsonl`。
- [G09](../../next/G09/progress.md)：双职三路三预设 18 档。仅在夹具内清空可选首胜池；主线在确认胜利边界送事件，沿用种子 103，270 场回响通过真实战斗获得 0 次直掉，14 片兑换 7 图样，第 15 场不加片，1,650 笔独立复算。与 P37 完整按键的主线分列。
- [Audit.cs](Runtime/Audit.cs)：直接取上两组产出的 18 份零直掉和 6 份未刷回响的终局准入存档，在新目录依据单人试炼每拍状态由 [RaidPilot](../P13/Checks/RaidPilot.cs) 投指令，六阶段过关。首胜锁写两次不落档，解锁只加结局标志，重启后再战无凭据、不动主备。共 24 次首胜、24 次再战，65,592 拍。见 [结局记录](joined/endings.csv)。
- [Transfer.cs](Runtime/Transfer.cs)：P21 的 16 份旧炉 v5 剑士，与 P37 召唤师组成合成双席名册，含设置、主备、角色 ID 和 J30 `CommitPair` 实发凭据。合成直接从结算边界输入胜负，未做组网。4 组一席已确认、8 组召唤师回响待领，另 4 组双席均待领。锁住 `.win` 时不得发布部分目录；损坏胜利记录、孤立回执和重复 ID 独立拒迁。解锁迁入同树后，设置锁写重试并保留旧键位/音量副本，剑士 v5→6 按炉阶、权益、全档对照，换席拒串领，回响与远征不能抢发。待领锁个人档、再锁 ACK，重启补认无重奖；只许新增对应远征权益键和结局。已有用户目录优先，不回灌安装旧档。见 [16 组迁档](joined/migration.csv)。

## 回退与接入

失败留存这次隔离目录和 `build.log`、`run.log`、最后成功的 CSV/JSONL，按失败组重建，不接入不完整输出。回退验证只复制独立 `CampaignProfile.backup-*` 全树到另一目录，以名册预览和账本重读检查原有两席、未决凭据、改键与设置。保留新版树并逐文件核对，未让旧程序覆盖新档；轮换 `.bak` 不能代替迁前完整树。

G12 正式接收仍等 J33 结论，J34/J35 验收另锁同版源码和玩家包，按当版结构重新审核夹具、数据、目录与指纹后再跑。此处未启动 Unity/Player、未触碰真实档、实体双机、真人、发布或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；交接由龙汇总。
