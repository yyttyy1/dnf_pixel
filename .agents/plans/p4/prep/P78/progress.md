# P78 · V11 两招、四精英与暮铃镇手记

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。交龙、P79/80/81。开发源和非开发对照源已在隔离副本合编；实战数据来自开发源的离线合成档。组队接线见 [P79](../P79/progress.md)，V11 正式合流仍按 [links.csv](../../journey/future/links.csv) 等 C2/C3 同版验证。

## 候选与接入

以下路径相对 `.agents/tmp/p4-prep-p78/`。摘要是各 `Project` 父目录 `candidate.sha256` 的 SHA-256；两套候选已逐文件核实，输入见 [inputs.sha256](inputs.sha256)（相对 `.agents/`）。

| 副本 | 起点与增量 | 项数 | 清单摘要 |
|---|---|---:|---|
| `Project` | J30 `ca5f03dd…` + [98 项](evidence/delta.sha256) | 2292 | `f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50` |
| `p74/Project` | P74 joined `ddf3432d…` + [90 项](evidence/p74.sha256) | 2283 | `ae14c2e61dc6dde71c6c79b5197a50c434d1e702d060b54ecff5689acb23a953` |

[join.py](join.py) 按 J26 → P38 的增量移植挑星、远岫、分层动作和四处原址挑战。保留 J30 的 J44 换图及单人抹平者，接入 P73 手记；P74 对照保留设置、迁档并排除开发动作检查。`RaidFighter`、`RaidFrame` 取 P23 对应差分；`EraserRaid` 内部五参构造复制并校验每席三槽，`SoloTrial` 传入 `skillLoadout.Snapshot(build)`，重试沿用入场快照。`SoloForms` 在单席绘制装备动作与按键、蓝耗或剩余冷却。

下游用 `run_path(str(path_to_join))['apply'](project)` 或 `join.py --apply <Project路径>`，返回或打印增量。只接受个人 `.agents/tmp/p4-prep-*/…/Project` 未冻结完整副本，父目录不含 `candidate.sha256`；起点为 J30、只装 P73 的 J30 或 P74 joined。已有 P78 时跳过，P80 从 J30 会自动接 P78；V11 组队在开发副本接 P79，V12 顺序见 [P81](../P81/progress.md)。冲突停用该副本，从上游重新复制。不要使用早期缺 `RaidFighter/RaidFrame` 的 96 项增量。

## 实测与复核

- [开发](evidence/compile.txt) / [非开发](evidence/nondev.txt) 两套 Campaign JSON、C# 表导出比对及配置校验均通过。C# 9 分别编译 234 / 235 源；各有 `M4Game` 未用字段 CS0169 三条。复核了两套 `compile.rsp` 的源码集合、开发宏及 DLL 四个开发标记的有无。成功日志取 `dev-build.txt` / `nondev-build.txt`，仅统一 LF。混入早期 CS1729 的追加日志、旧摘录与旧清单原样留在私区 `archive-before-close/`，不作当前版证据。
- [双职三路](evidence/dual.csv) 6/6 到 50 级、14 或 16 战、36 项权益，七份录放输出与 J26 一致。[三构筑三路八分支](evidence/routes.csv) 72/72 首胜、再战且凭据未变，战斗与账本同 J26；两组录放前后清单均为 `f02288c7…`。[成长](evidence/growth.json) 1650/1650 行，七张表同 J26，含 270 场回响。
- [剑招](evidence/sword.txt) 19584 项，[双职四精英](evidence/hunts.txt) 309 项，含失败、重试、撤回、锁写与复访；[两招各战四精英](evidence/cross.txt) 与 [打断判别](evidence/cut.txt) 同 P38。[单人终局](evidence/solo.txt) 两招各装 F/G/H，错槽拒绝，重试后过六阶段并重读结局；[动作](evidence/poses.csv) 432 行同 P32，命中第 12/23 拍。
- [手记夹具](evidence/journal.txt) 2156 项断言，含改键、追踪与取消、名册隔离；日志中的 J26 为沿用的夹具名。[换图与单人重放](evidence/map.txt) 用 J32 夹具，三份名册、两职三构筑，共 6 次首胜、6 次锁写恢复、6 次再战，见 [构筑](evidence/map-builds.csv) 和 [阶段](evidence/map-phases.csv)。无引擎画面、真人手感、Unity/Player、实体双机或发布验收。

## 复建、复验与回退

根目录 PowerShell，`join.py` 不传 `--out` 自动新建唯一私区；以下用一次性目录名示例。`verify.py` 默认读已交开发副本；验新副本时传 `--home` 指向 `Project` 的父目录。编译会在该父目录刷新响应文件、DLL 和追加日志，复跑请用新副本，勿覆盖留证目录。

```powershell
$pkg = '.agents/plans/p4/prep/P78'
$lab = '.agents/tmp/p4-prep-p78'
python -B -X utf8 "$pkg/join.py" --out "$lab/check-dev"
python -B -X utf8 "$pkg/join.py" --p74 --out "$lab/check-release"
python -B -X utf8 "$pkg/verify.py" nondev --home "$lab/check-release"
foreach ($suite in 'checks','sword','hunts','cross','cut','solo','journal','poses','growth','dual','routes','map','rejoin') {
    python -B -X utf8 "$pkg/verify.py" $suite --home "$lab/check-dev"
    if ($LASTEXITCODE) { throw $suite }
}
python -B -X utf8 "$pkg/join.py" --rollback "$lab/check-dev/Project" --out "$lab/back-dev"
```

`rejoin` 包含 HUD 冲突拒写和恢复后接入；留存的重接副本逐文件同开发候选。开发回退副本 `recovered/Project` 2235 项已核回 J30。非开发回退同命令改用 `check-release/Project` 及另一空输出目录，目标 P74 joined，未单独实跑。源回退不触碰角色档，旧版配迁前完整档案。

[原始证据清单](evidence/checked.sha256) 相对 `.agents/tmp/p4-prep-p78/`；[总清单](evidence.sha256) 相对本包，排除自身。收尾只核验既有文件、归档与记录，未改脚本、候选、工程、上游或真实档，未重跑通过项目、未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；本文件兼作独占阶段交接。
