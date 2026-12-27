# P77 → C1 · 空差分预演，2026-12-26 上海

`D:/dnf`，`master@0ae590c`。离线预演通过。只用 P74 默认非开发隔离源，**没有登记首发故障，没有改数值、协议、存档或提示，没有签出 C1**。正式前置仍是 J35 冻结及 C1-S/N/U 同版复验。预演 [版本变更单与结果](result.json) 的 before / after 相同，delta、launchDefects 为空；pending 明列未验项。

在工程根执行，Python 3.13、.NET 8 SDK、项目已有托管引用。首条一键重建加全跑，每次只新建 `.agents/tmp/p4-prep-p77/run-*/`；第二条复用已有 P74 源并要求空差分选例逐项相符。后两条只选例及校验，不运行游戏代码。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P77/run.py
python -B -X utf8 .agents/plans/p4/prep/P77/run.py --project .agents/tmp/p4-prep-p77/export/prepared/Project --check-plan .agents/plans/p4/prep/P77/selection.json
python -B -X utf8 .agents/plans/p4/prep/P77/run.py --select-only --changes migration prompts
python -B -X utf8 .agents/plans/p4/prep/P77/run.py --select-only --changes prompts migration --check-plan .agents/tmp/p4-prep-p77/run-obeo8a_e/selection.json
```

第三条输出的新目录可替换第四条中的 `run-obeo8a_e`。不加 `--select-only` 时无论如何选例均执行原驱动完整矩阵，另核所选每条都在实测结果中。`--changes` 只描述拟变更范围，不能以它放行异版。选例和正式重跑前置由 [impact.py](impact.py) 独立生成，组合取并集、去重，先迁档再协议最后提示；`--check-plan` 时需另行明确这次的 `--changes`，防错用其他范围的清单。

| 触发 | C1-S | C1-N | C1-U | 同版复验范围（本工具不签收） |
|---|---:|---:|---:|---|
| 空差分 | 102 | 24 | 110 | 全部 |
| migration | 102 | 16 | 9 | G12、J31、J45，升级续玩、切席、重领 |
| protocol | 30 | 24 | 29 | G12、J31、J45，房主互换、断线续局和结算 |
| prompts | 48 | 10 | 110 | J31、J45，读招、改键、低帧、静音和拒绝提示 |

**实测。** 首轮 `dev-93a1a6xd`、无参数整轮 `run-bal2q_9t`，C# 9 三份编译清单与结果对齐，均仅既有 M4Game 3 条 CS0169。整轮 [结果](result.json) SHA-256 `33b9287660487e563032398bdac759434a2e6e4dd4172ffb6081bc9ca016f9f8`，[选例](selection.json) `2cacf0ea8ec44253d318fac5fd7fde3ab54d38ceb25148fbe8b304f799a5cae0`。

- [run.py](run.py) 锁 P74 `prepare.py`，调用默认 `--out <个人新目录>`。P20 `projects.inspect` 前后核 1,488 项及相邻清单 `4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048`，规则 `0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096`，v6 / DuskHall1 / 0.9-J30 / E2。输入须在 `.agents/tmp`；实测未剔除的 `export/Project` 拒绝。P74 另交 `--fix-join` 为独立候选，须另锁同版后复验。
- [rehearse.py](rehearse.py) 按 [输入指纹](inputs.sha256) 取原驱动，三个分支从同份 P74 复制必要代码和规则。S 保持 P37 的空目录保护，P30 已含，只换物理键适配；两职三路 102 组、12 对切席、双损和新版主档各 6 次，`cases.csv`、`samples.zip` 逐字相等。N 取 P58 原 Checks 与 P13/15/16 夹具，J30 已含 E2/J29 等，未重贴；本机 TCP 双房主 24 组、306 项观测与原 TSV 一致，错版为 0.8/0.9 合成标签。U 用 P59 原观察点及录放器，两进程各跑 110 条带、18,504 逻辑帧，五项摘要和关键帧对齐。所有原始日志、轨迹、合成档仅留个人临时区。
- [rollback.py](rollback.py) 调用 P20 audit 只读模式，在 P77 自建两对无执行内容的合成目录、ZIP 与独立锁，校验从 fixture-6 退 fixture-5 的增删替换方向，`applied=false`。12 组以安装原件及 v5.original 复核整份迁前树，另存 v6 主备与原件到 `preserve-v6`，只有独立 `isolated-v5` 给旧版使用；前后核原树，未动原档。错包、错锁、同版退、错档、原地覆盖及跨树备份均拒。另实测 6 项版本漂移与 5 项缺漏拒绝，错范围清单退出 1，正确组合换序重验退出 0。

**接收和回退。** P75 的 G12 预验可用 `python -B -X utf8 .agents/plans/p4/prep/P75/run.py --project .agents/tmp/p4-prep-p77/export/prepared/Project` 显式指定相同输入。J35 后另建新副本、重锁基线和独立期望，用 P20 核真实包与锁，重跑同版受影响项及投诉路径。若有实际问题，分别附修前失败、修后通过、相邻场景、恢复方法，重对 1.1 基线；无问题沿用 J35。撤回本预演只需停用 P77；真实退版应保留当前包、当前整档、旧包和迁前整档，使用独立旧环境，不把轮换 `.bak` 作为迁前树。未测真实包启动、旧二进制、新旧实机互联、实体双机、Unity/Player、真人或发布。未写其他包、共享记录或真档，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占区在本页交接。
