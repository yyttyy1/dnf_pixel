# M4 首章真实首胜包与抽选｜2026-12-25

`D:/dnf`，`master`。已交 `profile-join`，其 `assemble.py:install` 已加载本包。仅写 `.agents/plans/m4/c1-grants/`，未接入正式工程、启动 Unity、读取玩家档或提交 Git。真机手感、正式入口和地区综合验收由汇合方继续。

在工程根目录执行 `python -B .agents/plans/m4/c1-grants/verify.py`，实测退出 0。脚本在本包临时 `run-*` 目录套用 `profile-join`（含 v3、工坊、旧档差额与本差分）、`c1-room` 和 `chapter-route`，重新导表，用 PowerShell 7 编译并运行结算组真实战斗脚本。脚本仅调整临时测试副本：v2 夹具改用 `EncodeLegacyV2`，按新保底修正材料与旧档差额预期，传入无效测试物品以检查参数不受信，插入 `GrantTests.cs` 的逐战差分检查。档案均为私有合成档。

## 合并边界

- [grants.patch](grants.patch) 修改 `Assets/Scripts/Progression/ChapterClaims.cs` 与 `ProgressionService.cs`，基于 `settlement` + `regional-claims` + `v3-capacity` 等叠加后版本。由 `profile-join/assemble.py` 统一装配，不再二次应用。`OpenChapter(..., string[] mixedItems, ...)` 兼容原签名，数组可空且不参与结算。旧 `ChapterItems` 已移除，旧楼层入口仍按原规则，只有加权抽选算法共用。
- 首章必须核对 `RoomCleared.Detail == nodeId`；以 `clear:<node>` 查 `firstClears` 并核对 `RewardId`。真实首胜一次给齐固定包，若 `optionalPool != 0`，只从指定 `DropTable` 的非保证、仅首胜、物品行按权重抽一次。先计实际装备数量，再按 `inventoryCapacity` 整笔提交。图纸来源是 `clear:<node>` 和表中 `blueprints`，回执显示名称。旧 XP / 旧保底池不叠加。`ChapterClaims.Pay` 与区域共用，对尚未领取的权益才加 XP；40 条 Quest 与 40 条 Reward 逐条对照，Reward 仅为 XP 投影。
- `LegacyBridge` 的 floor:1/2/3 → C1-01/02/04 映射、XP 与物品差额由 `profile-join` 负责。已见实战标记不补发、不重抽。勘察只写经验权益，不写 02/03 实战标记；标准线回打按实际首胜发物资，无重复 XP。

## 实测结果

- 标准、桥、钟各走有无救援共 6 线；真实 AI、逐帧输入、每场回镇重载，结章分别 1,880 / 1,960 XP。标准共 4 战，捷径 2 战。首房铁矿 6、灰木 5、铃绳 1；02 灰木 2；03 铁矿 1、灰木 1，抽池 1；04 残片 1、塔印 2、靴与剑各 1，另有两张图纸。以上均另抽一次，池序 1/2/1/3。桥钟结章后回打 02/03，矿木由 6/5 变为 7/8，经验不变，换路线打首领不重复支付。
- v0 无领取证据不推断，v1/v2 三层旧档 270 XP 补 190，已救援另补 80，追加两件固定装备后不再重付。稀疏 1+3、旧新凭据并存、旧入口被锁、并发争领、坏档保护、真实救援后战败和首领写盘失败重试均通过。
- C1-03 用真实清场事件直接调用内部结算：满包两次 → 模拟腾出一格 → 锁 `.tmp` 写失败 → 原编号重试成功，只发一次包与抽选，仍 1,180 XP。拒绝同号、换号、清空短期请求缓存后重放。另拒绝错房、缺节点、失败和 `Victory` 事件，以及错权益、未知池、零数量、池混 XP、可重复行、无效权重 6 种坏表。

token 用量或压缩阈值不可读取，无法精确判断 90%；本文件作独占目录阶段交接，主会话负责统一汇总。
