# HubJoin · 双职十页五景 · 2026-12-27 上海

`D:/dnf`，`master@cc5f7a28`。交龙的唯一只读副本 `.agents/tmp/p4-game-hubjoin/Project`：[清单](candidate.sha256) 1,838 件，SHA-256 `e4a99db3aba304200fa79d1448aa8147196d4dc7c3dd68c18851d707f508f3d9`。父版为 [V13](../V13/candidate.sha256) `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`，1,769 件。[增量](delta.sha256) 新增 69、改 15、无删除。[完整覆盖包](overlay.zip) `81308f8028172cd750f8b528f65aced4d1263f531f14afaca198c556ccd16373` 包括图和 meta；[代码差分](changes.patch) 仅供审阅。[证据](evidence.sha256) `8d40f80103b0dbb2f4ccc87ae88ef8a55c1b3cac2f34e2924fca620ef420ba47`。

在 V13 之上移植 [Hub](../../ui/Hub/progress.md) `sword-revtwq0e` 的 **Entry 后**界面差分。角色 P、背包 I、任务 J、交易 T、商店 B、分解 V、拍卖 O、邮箱 L 从街上或冒险册进；引路见任务追踪与街区图，结算由战斗自动进入。桂婆婆保留商店入口。技能 K 走原学习与装配，任务与技能离开冒险册后由 WorldDriver 接管。冲突时个人改键优先，鼠标仍可选页。保留 F2 名册、F3 大厅及其备用键、职业门槛、剑技道场、召唤试炼、双人远征、四精英、手记追踪、合奏和雾渡。交易页在没有配对席位时只备价，未接 Exchange、Skin 或 V14。

暮铃镇顶栏「城镇风格」可预览原貌、春庭、雾港、雪松、夜市。左右换景，交互使用，暂停取消；`town-style-v1.txt` 随用户目录跨角色共用，随时可还原。只替换底图，沿用剧情层、遮罩、航灯和交互坐标。下游灯会仍需基于 V13 的 `ReadKeepsakes` 与支线注册接线，别用风格偏好覆盖角色节庆状态。V14 合流保留 `M4Game` 的 `LoadStyle`、失焦清报价，`QuayHud` 的 `QuayLead`、`FerryBoard.Site` 与 `RouteKey`，`CampaignTown` 的 `RouteHighlightGate`，`CampaignHud` 的 `HuntResult`、`DrawResult`、`JournalFirstPage`。多人保持 Lobby 心跳和权限。Exchange 应仅接增量，保留 `MarketBook`、v7 编解码和镜像写入，勿整包覆盖名册或 TownAtlas。

## 复建与回退

根目录用 Python 3.12+。保留 `game/V13` 工具与只读 `.agents/tmp/p4-game-v13/Project`。默认复建只依赖父版及本包，不依赖临时剑士工程。`--from-hub` 从原 UI 差分复原，需另保留原 UI 的 `Project`、`before` 及两份清单。命令每次另建目录，`--undo` 只接受本任务下未修改的 `Project`。复验需本机离线托管引用、.NET 8、P31/J16、V13 回放输入和 UI 测试源。

```powershell
python -B -X utf8 .agents/plans/p4/game/HubJoin/compose.py
python -B -X utf8 .agents/plans/p4/game/HubJoin/compose.py --from-hub
python -B -X utf8 .agents/plans/p4/game/HubJoin/compose.py --undo .agents/tmp/p4-game-hubjoin/Project
python -B -X utf8 .agents/plans/p4/game/HubJoin/verify.py --project .agents/tmp/p4-game-hubjoin/Project --stages compile ledger matrix chorus hub undo
```

`build-jrwuwmwv/Project` 源差分初建与上述交付副本的覆盖包复建同指纹；`rollback/Project` 逐件等于 V13 原版。**目录世代仍 v13，角色存档外壳从 v6 到 v7**。同世代不触发 `before-v13` 整目录复制；切版前另存整份合成档目录。升级后换回 V13 时另取原目录完整副本，保留新版现场，不拼主备，不将 `.v6.original` 单文件当整目录回退。

## 已验范围

[原始结果摘录](checks.txt)，离线分阶段验证（日志路径相对 `.agents/tmp/p4-game-hubjoin/`）。四组原源编译 1/315/49/10 通过，既有 CS0169 共四条。`verify-hb1iwv_i` 账本双职 104+6、经济 288、拍卖 40,000；夜航 8 席 16 组 93,339 断言。`verify-yjg35yn8` 合奏、技能、手记及四精英回放通过；夜航与合奏 CSV 均逐字节等于 V13。

`verify-gzavgm3a` 托管控件记录器实跑原菜单、七页、手记、街区图、结算和风格方法：剑士 242、召唤师 245 检查。含侧栏不相交、九键改绑及鼠标后路、大厅切入、角色到背包实例、失焦撤价、购买实扣重开、五景预览与重读、文件占用回退、缺图、战败回镇。输入和绘制使用记录器，旧页及大厅只测入口与切换，未测实体连接。`verify-m3pi9tbv` 回退 V13 生成两席 50 级三槽及 J 改键，副本先后转 v7、混合重开、角色共享风格、未提前发夜航奖励。旧读取器拒绝 v7 且未写入，重开迁前 v6 原件两席和改键相符，原目录逐件不变。

仅独立副本、合成档与离线编译回放；未启动 Unity 或 Player，真人、渲染及实体双机待验。未写根工程、上游、真实档、生产包或 Git。本文件兼独占范围阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
