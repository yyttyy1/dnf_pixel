# 暮铃镇 · 三套城镇界面试选增量

2026-12-27，`D:/dnf`，`master`，首版核对时 HEAD `67a638d0`。第二轮试选已冻结，已通知构建及实拍组。`SHA256SUMS` 摘要 `795a805ccebb4fd02402fce50e4b30187adea2e5ff831142d6186ad46b0c6b73`。`overlay/` 共 29 件：17 个界面源文件替换，6 个新源文件及对应的 6 个 `.meta`。基准 `.agents/tmp/p4-walkbuild/run-walk01/Project` 为五景剑士比例修正版。仅界面，不含独立终局修正。

第一轮完整界面清单及覆盖层保存在 [v1/](v1/progress.md)，28 件已复核。第二轮仅变三处：`TownStreetHud.cs` 收小 A 身份牌、任务签，六图标改悬停提示，青棠发言按句换行；`StreetRouteHud.cs` 统一移除街上路径、到达行的重复互动键，保留白石等后续目标，地图注明「回街上后按 Z 互动」，支持改键或未绑定；`GuideHud.cs` 将冒险册短按钮文字上移 3 像素避开下边框。B、C 两份原稿和其他 24 件与首轮逐字节一致。

街道 A 铜铃青釉、B 纸墨游记、C 绯红战徽由 `TownLook.Index` 选择，启动默认 A。城镇风格页悬浮条上三组按钮中心（1280 × 720）分别为 `(495,586)`、`(692,586)`、`(889,586)`；选中即切，`Esc` 或点右上 `(1154,42)` 回街上保留界面至游戏退出。五景选择和还原保持原来的独立写入路径。站点、冒险册、任务、地图、设置与多数子页沿用原业务，框体、按钮随主题切换。战斗、候钟埠、远征与独立按键编辑器不走新菜单皮肤。`M4Game.OnDestroy` 清理边框、图标和战徽的运行时纹理。

在根目录运行 `python -B -X utf8 .agents/plans/p4/solo/TownJoin/join.py <动作>`：

- `check`：只读核验增量、基准清单及差异、检查新增 GUID 无重复。`base.sha256` 摘要 `adf9383d5b8bf19abfad87efe508c37a637672a47a07a8c5512ec7a7b02b3228`，`changes.diff` 摘要 `bbb6ff2e6970a10f1616465142ea4022fd77ad98fcbf998bdfbfbc370639465f`。
- `replay`：新建隔离目录，从基准和 `changes.diff` 重放 17 件修改，合入 `TownHud`、`TownPaper`、`TownCrest`、`TownFrames`、`TownEnamel` 的五件源稿及本目录 `overlay/Assets/Campaign/Runtime/Adventure/TownLook.cs`，生成固定 GUID，复核 29 件摘要。第二轮 `.agents/tmp/p4-townjoin/replay-87t_npa4` 已逐件一致。
- `compile`：复用基准 Unity 2022.3.62f3 的 Windows Player 响应文件，重定向输入与输出至隔离区，用 Roslyn 编译；255 个 C# 文件通过，退出码 0，无诊断。记录位于 `.agents/tmp/p4-townjoin/player.rsp`、`compile.log`。`assemble` 和 `freeze` 仅供下一版开发时重新合流，不用于核验已冻结版本。

隔离验证 `.agents/tmp/p4-townjoin/checkroute.ps1` 提取实际 `RouteDirections`，用模拟路径覆盖到达与上下左右、Z / Enter / 解绑、街上 / 地图共 30 个输出。全部符合交互键与目标规则。`rollback.py` 在 `.agents/tmp/p4-townjoin/rollback-oup5xp7m` 从本版恢复 [v1](v1/SHA256SUMS) 的 `TownStreetHud.cs`、`GuideHud.cs` 和五景原版 `StreetRouteHud.cs`，首轮 28 件及基准一件逐项相符。

构建只在新的五景工程副本按 `SHA256SUMS` 复制 `overlay/Assets`。完全回退首选原五景副本，或以 `base.sha256` 逐件恢复原 17 件，去掉仅本增量添加的 6 个 `.cs` 及其 `.cs.meta`；无需改玩家存档。本组核对首轮实拍、制作源代码和离线编译，未启动 Unity 或 Player，第二轮画面与交互以同版构建和验收记录为准。token 用量或压缩阈值不可读取，无法精确判断 90%。
