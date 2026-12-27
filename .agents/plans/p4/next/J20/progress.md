# J20 · 双职业名册、v6 迁移与坏档恢复

2026-12-26（上海）｜已交 J23 隔离合流。J16 原件与根工程未改。完成 157 个战役源文件联编和合成存档验证，未开 Unity、Player 或真实角色档。召唤师仍为首章试验席，不能据此标记双职业全程通过。

## 接入

1. 在 `.agents/tmp/p4-j23/` 下由 J16 五目录独立副本先执行 G50。运行 `python -B .agents/plans/p4/next/J20/apply.py <工程副本目录>`，应用 [J20.patch](J20.patch) 并复制 [Assets](Assets/)；不要另行重复应用。相对于 G50 的 13 个改动和 8 个新增文件见 [changes.sha256](changes.sha256)。
2. 接 [J21](../J21/progress.md) 和 [G08](../G08/progress.md)，两者合流前必须补齐实际 `SummonGrowth.cs` 才能编译。按 J21 的接口在首章第一次逻辑拍前挂 `SummonGear.Attach` 一次，J23 负责首章试验席限制与 1–10 三路。不要打开召唤师未适配的二至四章、终局、回响或联机。J38 的 `P4/J38/idle` 首格用于名册肖像，缺图时仅显示职业；走跑动作由 J38 单验。
3. `Campaign(config,path,classId)` / `ProgressionService(config,store,classId)` 可省职业自动读档；名册明确传稳定 ID。`M4Game.config` 始终保留原公共配置，服务为每个席位使用 `SummonGrowth.Project` 投影。装备显示取 `game.Service.Catalog.Config` 和当前已提交预设。跨职业武器、错误技能、非法职业及名册错配拒绝；创角、改名、归档、预览和切换不改其他席位。召唤师九项首级指令；F/G/H 尚无战斗实现时隐藏换装选项，四个预留 ID 不下发。旧版 v2 导入仍按剑士目录执行。

## 存档与回退

- 名册 v1 读为原剑士，下一次变更写 v2；原 `default` 档路径不变。新角色在名册写锁内先创建独立 GUID 目录，回读档案及职业一致才发布。主档坏、备份可读仍优先回退。原件双损或单份损坏时，启动页允许重试、切至其他角色、取消或确认留档后新建；满席须先明确确认归档另一角色。损坏名册本身、未来版本、文件被占用等不按普通坏角色处理。
- [ProfileRecovery](Assets/Campaign/Runtime/Features/roster/ProfileRecovery.cs) 在原档 `.writer` 锁内再次核对两份字节与可读性，逐份复制至原档同级 `recovery-<GUID>/` 并校验后才发布新席位；原文件始终原地保留。发布失败允许重试，已验副本保留。恢复页独立重新载入场景，不调用尚未初始化的城镇控件。
- 旧档缺 `classId` 默认剑士，非法值或 v6 缺字段拒绝。v0–v5 先检查旧等级/余量，再按 [冻结的累计经验边界](Assets/Campaign/Runtime/Progression/ProfileLevelMigration.cs) 将 76,433 XP 等价迁到 G50，保留已领权益、装备、材料和待结算回响，不重发。预览不落盘；正式打开旧档在写锁内保存只读 `save.json.vN.original`，主档或备份均按实际来源逐字节核对，不依赖轮换 `.bak`。v6 不重复转换。出于回滚需求，部署前仍应保留完整旧名册、独立席位与旁档的副本；工程回退以合流前副本重组，旧版只能使用其对应副本，不能直接读 v6。

## 复验

`python -B .agents/plans/p4/next/J20/run.py`。从 J16 重新校验并复制五目录，G50 重新导表，核 17 项改动，应用 J20，接 G08 实际职业投影；以 J07 Win64 引用编译，PowerShell 7 在全新空目录运行 [名册](RosterCheck.cs)、[经验](MigrationCheck.cs)、[恢复](RecoveryCheck.cs) 夹具。仅使用当地已有编译器、J16 校验脚本与其冻结的 J07 夹具。

- 最终记录 `.agents/tmp/p4-j20/check-1zctsbxw/`，`compile.log` 只有 `M4Game` 原有三个未用字段警告；[检查输出](checks.txt) 通过。v0–v5 档、全部 76,434 个 XP 状态、179 组 v5/v6 边界、274 个非法等级或余量、满级待结算、留存及重载均通过。双职业新建/切角/卸装/预设/改名/归档/重载/重置、主坏备好、双损取消与确认、嵌套过深、写锁、竞态、发布失败、仅余单份、未来版本、席满、原件与输入/声音/显示设置字节不变均通过。
- J16 `input.sha256` 共 1,924 项，摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`；G50 摘要 `39a60029c23fa3ba441dac18f5c1cf6db3c34b621c12e50ad6ad5ce75e68ba80`。G08 `SummonGrowth.cs` 摘要 `5a19d192b86339df31e5e595262370a70ba0d95c40216fbfeda99b981f8c9f46`。本组合 `assembled.sha256` 摘要 `3409d79a8e1b8b51f514c0274d67498c539853b693d68e1675301ef90be05ef1`。复验结束第二次核对 J16、组合源码，均无漂移。
- [16 项交付清单](evidence.sha256) 摘要 `76f75eb238b2e85a4a3b902bac9b128e8e1eeec3b88b1ec0f91cda63bf504737`。最终补丁 SHA-256 `3c751e3ef1cf25f360359c0154d0e8481c0162e593a03deb8a462f8b090bbde6`，已与 [G08 输入清单](../G08/inputs.sha256) 对齐。测试只覆盖规则与存档，场景按钮点击、肖像显示、切角后视听和实战仍待同版验证。

本包为独立阶段记录；上下文占用和压缩阈值无精确读数。共享排程、交接及提交由龙维护。
