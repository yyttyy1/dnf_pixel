# P54 · G13 离线份数与转换 · 2026-12-26 上海

已在 `D:/dnf`（master@0ae590c）用 C# 9 实编复验。仅预制，不授权实装、不代签 G13/J37。两个职业池默认关闭，`mockPool:true` 仅启用虚构石种。没有修改工程、候选、真实档或共享记录，无 Unity、Player、外联、提交或发布。

在根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P54/run.py`。需 Python、.NET 8 SDK、J26 本地候选及 J26 编译用托管引用。脚本只在 `.agents/tmp/p4-prep-p54/run-*/` 建私有目录，锁 J26 清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，逐项核实际取用的源码、P29 表、P15/J29 和 P57 输入。默认与 [198 项指纹](inputs.sha256) 和 [151 行实测](trace.tsv) 逐字比对，审核变更后才用 `--write` 刷新。仅 M4Game 三条原有 CS0169。首次取证 `run-3e8d2ht1`。

## 验证

- [Check.cs](Check.cs) 的 `Probability` 枚举 10,000 对百分位，逐项比 [P29](../P29/report.json) 一枚及三枚分布。第 4、5 份条件概率各 25%，首次出在 4/5/6 份为 2500/1875/5625，三枚 12–18 胜。关闭提前概率，按 P29 原顺序跑 46 笔，回响和抹平者交替，第 6/12/18 胜各一枚。68 行双职装备、反面、炉印的名称或 ID、效果 ID 和操作名均不可兑换；未做战斗数值验收。
- `Echo` 实调 J26 `EchoLedger.Record → Clone → Grant`，七图样全满后再 6 胜，回响片 7→7，模型得一枚。`Pairs` 按 [J29 的 12 行](../../next/J29/evidence/balances.csv) 重建双剑、剑召、双召各交换房主两局，原 `ExpeditionSettlement.CommitPair` 生成票，重开 `ExpeditionLedger` 核原票与 ACK。个人首胜键保持原样，6 次再战仍各计份，12 次重投无增量，错席拒绝。原首胜键取自样本；不模拟 J29 个人首胜写档，胜局种子为夹具输入。
- `Exclusions` 在 5 份时用 P57 `SideActivity` 三种合法玩法标识、`SideRequest.MirrorTicket` 认可的双人镜厅票型测试；都不发份数。四精英、挂机、练习、失败、未确认、旧局、缺种子、错事件均不动账。再胜才出第六份。未运行支线战斗。
- `Recovery` 给合成胜局标记跨年时间，原始待领请求落盘后独占 `.writer`，第 4 胜写失败仍是 3 份；隔日重建账本、重放原种子，提前获得一枚，与无故障对照逐次一致。丢 ACK、换种子、拆解及兑换两次独占锁、过期并发兑换均验证。文件实际写锁和原子替换；时间是测试标签，代码不读取系统日期。未测真实断电或网络。

## 交给 P71 与 G13

1. P71 只取 [Runtime/Conversion.cs](Runtime/Conversion.cs)，无依赖。`DnfPixel.P54.ConversionView(allowedStoneIds, inventory, sand, equippedIds, referencedIds, locked)` 中 `inventory` 用 `Stone(instanceId, stoneId)[]`，引用均按实例，`referencedIds` 取全部预设并集。`PreviewSalvage(instanceId)` 与 `PreviewRedeem(stoneId)` 返回 `ok / invalid / locked / missing / equipped / referenced / incompatible / no_sand`。每步 1:1，许可表只传本职业同池已授权项；缺授权传空数组。槽位同技能去重、装备资格、战中预设切换归 P71/J37。
2. G13 取 [Runtime/Budget.cs](Runtime/Budget.cs) 和转换文件，随 J26 `DnfPixel.Progression.DeterministicRng` 编译，接线执行例见 `Check.cs`。按角色建账；固定 `RunId + PlayerId + stone:share`，与 `stone:convert` 分域，来源与种子变更拒绝。`Apply` 空回调只预览，提交时必须由持档方串行取最新引用并校验待领，原子落盘后才回 true。演示日志只在同版本、同池、同概率开关且只追加时重放；正式须在原个人事务中同时持久化结果、份数、凭据及物品，不能照搬测试日志或信任客户端填写的确认位。旧档从零开始，不追发历史。
3. 仅在 J35 冻结后复核：`Adventure/EchoCampaign.cs:PayEcho` 的 `p.echo.Grant` 同笔取 `EchoReceipt.Number/Seed`，不可用片数差；`SoloTrial/TrialEnding.cs:ObserveEnding` 只处理首次，正式再胜另需每局持久凭据；`ExpeditionSettlement.Resume` 首胜与已完成均要核本席当局票，必须在 ACK 前持久化新增权益。现有 J29 票不含种子，需未来由权威胜局保存、重投同一份种子与角色绑定；不能从首次结局键或时间推算。正式技能及兼容池另等 J36、V15 同版 D1-Check 后再走 J37。

默认命令 `run-1zc0v1f7` 已复验通过，输入清单摘要 `3bdf3220ccc06e2413bb883f2a46d3bdcb898f8da6661f38b0d4c6acdcc80a56`，轨迹 `d3c9c9d212a62ab7932b7b672ac0840672d5514cf1fce75f96a47ed5113860fc`。回退只需停用本包及私有合成日志。真人、实体双机和正式接入均未验。token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占区阶段交接。
