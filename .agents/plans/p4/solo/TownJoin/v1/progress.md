# 暮铃镇 · 三套城镇界面试选增量

2026-12-27，`D:/dnf`，`master`，核对时 HEAD `67a638d0`。首版试选已冻结。已通知构建及实拍组。`SHA256SUMS` 摘要 `9385d39df57bffd2739bffe5d34d8e9c510636e1c277216c0f52431edd80f6a0`。`overlay/` 共 28 件：16 个界面源文件替换，6 个新源文件及对应的 6 个 `.meta`。基准 `.agents/tmp/p4-walkbuild/run-walk01/Project` 为五景剑士比例修正版，既有美术、角色动作、地图、战斗、输入适配、存档均用该版。

街道 A 铜铃青釉、B 纸墨游记、C 绯红战徽由 `TownLook.Index` 选择，启动默认 A。城镇风格页悬浮条上三组按钮中心（1280 × 720）分别为 `(495,586)`、`(692,586)`、`(889,586)`；选中即切，`Esc` 或点右上 `(1154,42)` 回街上保留界面至游戏退出。五景选择和还原保持原来的独立写入路径。站点、冒险册、任务、地图、设置与多数子页沿用原业务，框体、按钮随主题切换。战斗、候钟埠、远征与独立按键编辑器不走新菜单皮肤。`M4Game.OnDestroy` 清理边框、图标和战徽的运行时纹理。

在根目录运行 `python -B -X utf8 .agents/plans/p4/solo/TownJoin/join.py <动作>`：

- `check`：只读核验增量、基准清单及差异、检查新增 GUID 无重复。`base.sha256` 摘要 `30d77f3c0e181110fc322c4b45d69737c1104844aed40e78680c3fece5a12049`，`changes.diff` 摘要 `fc09911e03a45b567541dc44671060280e8ef136f123c582341521928dcfc5b3`。
- `replay`：新建隔离目录，从基准和 `changes.diff` 重放 16 件修改，合入 `TownHud`、`TownPaper`、`TownCrest`、`TownFrames`、`TownEnamel` 的五件源稿及本目录 `overlay/Assets/Campaign/Runtime/Adventure/TownLook.cs`，生成固定 GUID，复核 28 件摘要。首轮 `.agents/tmp/p4-townjoin/replay-reyb7hk9` 已逐件一致。
- `compile`：复用基准 Unity 2022.3.62f3 的 Windows Player 响应文件，重定向输入与输出至隔离区，用 Roslyn 编译；255 个 C# 文件通过，退出码 0，无诊断。记录位于 `.agents/tmp/p4-townjoin/player.rsp`、`compile.log`。`assemble` 和 `freeze` 仅供下一版开发时重新合流，不用于核验已冻结版本。

构建只在新的五景工程副本按 `SHA256SUMS` 复制 `overlay/Assets`。回退优先直接使用原五景副本，或以 `base.sha256` 逐件恢复原 16 件，去掉仅本增量添加的 6 个 `.cs` 及其 `.cs.meta`；无需改玩家存档。本组只做源代码和离线编译，未启动 Unity 或 Player，实际画面与交互以同版构建和验收记录为准。token 用量或压缩阈值不可读取，无法精确判断 90%。
