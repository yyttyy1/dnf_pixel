# J30 修订 · 双席首胜恢复、战斗视图释放、修钟引导

2026-12-26 上海，D:/dnf `master@0ae590c`。**开发候选已冻结，交 J31、J32、G11、J45 同版复验，四包回齐后交 J33 重判。** 只读 `.agents/tmp/p4-j30-fix/Project` 及同级清单。旧 [J30](../progress.md) 完整保留。版本串仍是 `0.9-J30`，两端均核清单，不混用新旧版。根工程、P74 设置与 J34 接线未改。

| 清单/文件 | 数量与 SHA-256 |
|---|---|
| [原 J30](evidence/source.sha256) | 2,235 · `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` |
| [本次输入](evidence/inputs.sha256)，相对 `.agents/` | 13 · `4627f4232c70ed507672e62ef9c86947323f81f70d1ac9691ed629b8ed3569e4` |
| [修订候选](evidence/candidate.sha256)，相对 `Project/` | 2,235 · `69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389` |
| [回环编译输入](evidence/compiled.sha256)，相对 `p4-j30-fix/` | 149 · `47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047` |
| [改变项](evidence/changes.sha256)，无新增、删除 | 3 · `49a93903c2520299b7de4638676c9ba61e6bdb34e2420dc33d08729442d98e7d` |
| [Fix.patch](Fix.patch)，原 J30 上只贴一次 | `8972368021867afd3165ec696bb260df624103d4040b883118e6511a454e5d30` |
| [本包清单](evidence.sha256)，相对本目录，不含自身和此说明 | 29 · `30e92ca7202ed065515e93ca3f645ab233fbb00f5c2f0edfbd2cbf345c67e13b` |

**合入与回退。** 顺装 P89 `Receipt.patch` → solo/Player/close `CombatSliceView.Dispose.patch` → solo/Resume `Guide.patch`，每步均实际 `git apply --no-index --check`、应用、全树比对、C# 9 编译、反贴还原前一清单，再重贴。合并差分也实测反贴回 2,235 项原版并正贴回修订版。[各步摘要](evidence/stages.tsv)；[第一步](evidence/compile-1.log)、[第二步](evidence/compile-2.log)、[第三步](evidence/compile-3.log) 各 216 个运行源，仅既有三条 CS0169。[校验](evidence/tables.log) 758 个 GUID、287 个资源路径、14 个场景引用、双导出与旧表通过。回退可弃用修订树，或将 `.agents/tmp/p4-j30-fix/rollback.zip`（`b9d85b5885e5d57ab6f9b7ca519ab96c6a5dd3f6d2b46ef0cc04b7fa0737cbe2`）解至空目录，按 `source.sha256` 核对，已实解 `restore/Project`。仅回退工程，保留角色进度、身份与远征账本。

**同版实测。** 双端为同进程 127.0.0.1 TCP；所有档案使用临时合成角色。运行证据的范围如下。

- [原 J30 252 项](evidence/results.txt) 和 [74 条地图轨迹](evidence/trace.csv)：双职单人 C 六阶段、失败重试、写锁重读；双剑练习不入账；SS/SM/MM 各换房主，两席固定。7 房、6 胜、6 次战中重连；双召原房关闭后取原票，客席写锁解除重试。149 源仅 `ExpeditionSettlement.cs` 摘要变化，沿用旧 `J30/Probe.cs`、`probe.py` 夹具。下游请用修订版的 `candidate.sha256`、`compiled.sha256` 及 `Fix/evidence/compiled.sha256`，不要沿用旧输入锁。
- [首胜窗口 201 项](evidence/boundary/result.txt)：复用 J33 `Boundary.cs` 准入、F1 四组、正常胜利与确认路径，替换掉档预期为 [Recovery.cs](Recovery.cs)。剑士房主、召唤客席均确认后损坏主档，读备份并以原身份重开，结局标记和个人首胜键各 1，无待领票。主档仍损坏时重送为 `Retry`，主动 `SaveNow` 修复后原票为 `AlreadyCompleted`，二次 ACK 后主备字节等于损坏前主档。三四席仍拒绝，未实连。另跑 [P89 的 34 项](evidence/receipt.txt)，只重定向夹具目录与数据路径；含双职写锁、旧会话、二次确认、另一局再胜与损坏恢复。
- [钟线 15 进程](evidence/clock/run.log)：新剑士档升至 50 级、36 项权益、14 胜，试炼结局后重读；[38 组引导](evidence/clock/guidance.csv) 对照直接从两版 `GuideHud.cs` 取方法，修钟后的勘察、简报、守门人 3 处提示改变，其他 35 处一致。七份报告对 solo/Resume 原证据按 LF 比较完全一致。已修桥后路线未实跑。首轮 `events.csv` 混入先跑的 J30 地图事件，现已为各专项隔离工作目录并重新取证。
- [退出专项来源](player.sha256) 相对 `.agents/`：交付者在旧 Windows Player 的独立副本替换同版编译 DLL 和临时驱动，`trial-vt9f4c4k` 首战保存、重开 2 级，`trial-6xruzbwb` 先毁两个渲染器再三次 Dispose 释放动态 Sprite 和纹理。已核两份源文件均为修订 SHA 和三份无异常日志。该证据仅覆盖单独关闭补丁，本次整包未开 Unity 或 Player，没有实体双机、真人、录屏或发布验收。

**复验。** 仓库根执行 `python -B -X utf8 -u .agents/plans/p4/next/J30/Fix/verify.py` 只读核清单、原工程和回退；`python -B -X utf8 -u .agents/plans/p4/next/J30/Fix/build.py` 在 `p4-j30-fix/rebuild-*/` 从原版重建。`rebuild-3ucx87v0` 已从空目录复现相同清单、252 + 201 + 34 项和钟线 15 进程；房号和测试路径可变。需现存原 J30 五目录和夹具、本机托管编译引用、.NET 8、Git、Node、Python。未提交或发布。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在此交接。
