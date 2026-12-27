# P107 · 终局与远征蓝耗对齐

2026-12-26 上海，D:/dnf，master@0ae590c。交龙、V12 与 P109。默认仍是 P80 原费，`P94_LIGHT` 为隔离候选。只动本包与 `.agents/tmp/p4-prep-p107/`；未提交。未开放单人终局额外手令、引潮鹿或其他未支持技能。

## 接线与回退

取 P80 `build-ad63cws_`（清单 `db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0`）到个人未冻结、无链接的 `.agents/tmp/p4-prep-p*/…/Project`。在工程根目录按顺序运行以下命令，`<Project>` 换为工作副本路径；已有对应层时跳过该层。

```text
python -B -X utf8 .agents/plans/p4/prep/P80/modes.py <Project>
python -B -X utf8 .agents/plans/p4/prep/P94/wire.py <Project>
python -B -X utf8 .agents/plans/p4/prep/P107/wire.py <Project>
```

也可 `run_path(...wire.py)['apply'](project)`，前置为 P79 → P81 → P82 → P94 **全量**。已和 P109 对齐，P109 放在 P107 后，由 P109 独立验其开关。P95 的 `with_hud='book'` 非此输入，不可重复贴 P94。取消 `P94_LIGHT` 恢复原费和旧端兼容；反装先按倒序撤后续包，再 `P107/wire.py <Project> --undo`，彻底退版重新取 P80。15 项差分、末项冲突、重复安装拒绝、逆向还原、再装逐字节一致。[输入](evidence/inputs.sha256) 包含 J30、P80 清单、编译参数与上游包；[上游源码子集](evidence/upstream.sha256) 为模式层与 P94 后，非整个工程；[本层差分](evidence/changes.sha256)。

## 改动

- `TrialPlayer.TrialBreakCost` 直接读实际扣费字典，`RaidFighter.Read` 把同一阈值交给单人与远征；召唤师沿用 P94 `SummonGrowth` 投影及 `TrialInterceptCost`。倒流、打断、追斩、挑星/远岫、契约与手令的显示和判断使用对应费用。同步单人终局说明、技能栏、穿行、督工提示、剑招练习和三桩阵实耗统计。轻耗下破势/截令各 10，挑星与折返 8，远岫与踏垒 10，回哨施放 0，追加命中满足条件才另付 4。
- [ExpeditionMana](Runtime/ExpeditionMana.cs) 让 `ExpeditionForms.Version` 同时供大厅和正式席使用。原配保留 `1.2-orders-1` 且不追加字节；轻耗为 `1.2-orders-1-light-1`，在 `ExpeditionSeat.Rules` 原有公共表、席位、角色及房间校验中追加策略、回蓝、回哨、基础技、契约三态及手令费用。双方已有 Hello/Welcome 和重连复用同一校验。`P94_CD_ONLY` 仅留隔离标识，本轮未验。重连复用房主仍在运行的角色，按权威帧同步蓝量与冷却，客户端不补算。

## 复验

根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P107/check.py`。以合成档和 `127.0.0.1` 重建并校验留档，需本机 Roslyn 8.0.408、.NET 8.0.15 引用与 P80 托管引用。成功目录 `.agents/tmp/p4-prep-p107/verify-y5ex_if8/`。[记录](evidence/results.txt) 摘要 `94eaa334bc6f045e07ac998404ddc2059661365b82d662a61d44155dcb4215d8`。

- C# 9 开发条件库原配、轻耗各 251 源均编译成功，各有原有 3 条 `M4Game` 未用字段 CS0169。默认 P81+P82 运行输出与 P80 `mode-results.txt`、[默认矩阵](evidence/original-matrix.csv) 与 [HUD](evidence/original-hud.txt) 对 P82 逐字节一致。轻耗每职 229 种布局过双门；每职回响与终局各 18 路重试，六阶段逐槽核准入、实放、禁用、回镇不改档。[轻耗矩阵](evidence/light-matrix.csv) / [HUD](evidence/light-hud.txt)。
- [原费 56 组](evidence/original-thresholds.csv) / [轻耗 53 组](evidence/light-thresholds.csv)：夹具仅注入按键前蓝量。打断分别测单席与双席 `RaidFighter`；两剑招和六手令逐槽走 `ExpeditionIntent`、实际输入、冷却、实扣、`RaidHud.Render` 文本与改键 H→U。差 1 蓝拒施且不扣；恰足扣至零，轻耗回哨仅测 0 蓝。另验回哨命中附加单收据、三桩阵回蓝与实付。
- 双职业互换房主，原费和轻耗分别 4 场 TCP 断线跨第 120 拍、重连按住至松键、打完并解锁。剑士破势后 75→75 / 90→92；召唤火狐后 68→68 / 92→94；双端蓝量、技能冷却或契约余时一致。旧价 P81 另有 6 次折返/踏垒断线与 4 场旧装通关。
- [跨程序集 TCP](Peer.cs) 8 组，交换房主：默认与未接 P94 的 P80 modes 可互认；轻耗与旧端版本互拒；外层同名而原费/轻耗不同、轻耗同名但踏垒 10→11 均由双方拒绝，未开战。实际同进程不同程序集本机回环，未跑实体双机、大厅画面、Unity/Player、真人或发布验收。正式依赖照 [links.csv](../../journey/future/links.csv)。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占约定仅在本页交接。
