# P74 · J30 非开发源与 J34 远征握手修复

2026-12-26 上海，`D:/dnf master@0ae590c`。J34 取 **`joined`**。已交下游的 **`export` 保留原样**，仍用于 P75/P77/P78 等对照；它有可复现的 F1 入队缺陷。两份的 `Project` 均为五目录、无衣橱实验资源的接线工程；`prepared/Project` 才是 P31 排除开发依赖后的非开发源。各自上一级 `candidate.sha256` 摘要如下，临时根 `T=.agents/tmp/p4-prep-p74`。未出玩家包。

| T 下路径 | 项数 | SHA-256 |
|---|---:|---|
| `export/Project` | 2230 | `ac4dcedb4db884b1aa3cb4402e673bce16835cc300a191c9b787c1bcf92190e5` |
| `export/prepared/Project` | 1488 | `4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048` |
| `joined/Project` | 2230 | `ddf3432df8ca203170e1130e0f4172016fffe9a5107c16f3b379397d27805101` |
| `joined/prepared/Project` | 1488 | `bcab5d75b997bbcf0cb12dccadd1b7bf1ab251834c728399897b637030a79f88` |

## 复建与接收

工程根 PowerShell 示例；目标须在个人 `p4-prep-*/` 下、父目录存在、末级不存在。省略 `--out` 则在 P74 自建 `run-*`；下游请显式指定自己的私有输出。`--project` 可传另一份同指纹的 J30 `Project`。Python 3.13、Git、Node、.NET 8、Unity 2022.3.62f3 托管编译器与 J16 的原引用响应文件。只运行离线工具。

```powershell
python -B -X utf8 -u .agents/plans/p4/prep/P74/prepare.py --fix-join --out .agents/tmp/p4-prep-p74/rebuild-01
python -B -X utf8 -u .agents/plans/p4/prep/P74/verify.py --project .agents/tmp/p4-prep-p74/rebuild-01/prepared/Project
python -B -X utf8 -u .agents/plans/p4/prep/P74/loopback.py --project .agents/tmp/p4-prep-p74/export/prepared/Project
```

- [prepare.py](prepare.py) 不带 `--fix-join` 复现 `export`。读取 [inputs.sha256](inputs.sha256)（相对 `.agents/`）及 P36/P73 下级清单；J30 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` 2235 项逐件验。J26 开发/发布差只取 [11 件实验资源剔除](removed.sha256) 和两份 J56 正式索引，均检查 J30 对应原件一致；保留 J44 地图。原 P73 `wire.apply` → P36 `compose`（[设置差分](settings.patch) 保留 J30 取消连接，活动队伍、等待连接、练习均提示本机设置不暂停）→ [远征迁档](Expedition.patch) → J34 [Join.patch](Join.patch) → P31 → P20。J34 相对 J30 的新增或变动 [26 项](delta.sha256)。原 `M4Game.Awake` 在名册前解析用户区，角色、设置、输入、双钟大厅共用同一根；返城、地图、J30 E2 版本和存档 v6 接口保持。失败弃该次新目录，不消费未完成的清单。
- 两版逐项核实，只有 `Adventure/QuayWorld.cs` 不同。已有 `export` 的接收副本只需在 Project 内 `git apply --no-index --check <绝对路径/Join.patch>` 成功再贴一次，重算清单；有新变更冲突则停。`joined` 勿再贴。[solo/Resume/Guide.patch](../../solo/Resume/Guide.patch) `0bdda05c16ce43123814c6d7ef7023d0729e1da4ae0d39b31862789bd28161ad` 修复已修钟楼引导，两版 `--check` 均过，未合入；由 J34 对同版另接并重验。后续应取正式确认的同版输入，勿把此预制视为 J34 签收。
- 回退：P36 接线与 P74 差分在独立副本均逆贴并对照原件；需完整回退时弃新树、复用锁定 J30 开发原树。旧安装目录仅迁入，不覆盖已存在用户档，保留 `CampaignProfile.backup-*`；不要以旧树或备份覆盖已有新版进度。若故障仅在握手修复，可在独立副本逆贴 `Join.patch` 退到 `export`，该版有已知断线问题。

## 实测

[results.json](results.json) 摘要 `9861372f6190b9bff166d904fa40c35f310b83436f1341b4e3f66756e90f990e`。两版均通过：

1. P31 C# 9 非开发宏编译 Characters 1、Campaign 219、Assembly-CSharp 49 份，另编 Editor 10 份。剔除 MCP 等五依赖、401 个 GUID，P20 三个运行程序集扫描、四角色索引零调试字段、755 GUID、14 场景引用、两种 Campaign 导表和原表检查通过；变更摘要、实验残留和重复设置补丁反例被拦。仅原有三个 M4Game 字段 CS0169。
2. [verify.py](verify.py) `verify-0eao7vo5` / `verify-ebcoyw_6`：P22 104 项设置、改键、超时与双端练习回环，加 [Menu.cs](Menu.cs) 7 项菜单（等待、入队状态由适配器模拟）。P30/P36 + [Outbox.cs](Outbox.cs) 145 项，实际 Windows ACL、写锁、重试、中文路径、归档与备用席、只读旧安装、迁后用户目录优先；复制到临时树后才检查远征编号、已发布 `.win/.ack`、孤立回执，坏档阻止迁入，`.tmp` 保留但不发奖。复读召唤师、F1、1366×768、静音 29，临时追踪未写档。手记 2156 项与原 P73 日志一致（旧日志的 J26 是测试标题），双职三路四章、四分类、补偿、取消、换角、入档、16 条路径。测绘为离线记录器，部分胜败由合成事件触发。
3. [loopback.py](loopback.py) `pair-nh2_d86j`：读取 J30 `compiled.sha256` `7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba` 中夹具，仅用 P74 副本内项目源；沿用 J30 渲染边界，本机 `127.0.0.1` 双端 E2，实际 F1 走大厅快捷键、菜单状态适配，非实体键鼠。先用 `export` 实证[握手遇 F1 断开](before.txt)，新副本贴 `Join.patch` 后仅已连接且有席位的大厅可在设置打开时接入，仍拦截确认；关菜单后恢复。[实跑 318 项](after.txt)，等待帧导致计数可变。双职单人失败重试与结局、SS/SM/MM 各换房主双胜双重连、丢 ACK 重建房间、写锁后补领通过。补丁后的源与 `joined` 文件指纹一致。前半段日志中的异常是需精确匹配的旧版反例。

仅上述私有区交付；未改真实档、共享根或上游，未启动 Unity/Player，实体双机、设备听感、真人体验、发布与同版签收未验，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；本包内完成交接。
