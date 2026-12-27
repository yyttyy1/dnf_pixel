# Win15Walk · 双职业单机入口与走路比例复验

2026-12-27 22:09 上海，`D:/dnf`，`master`，核查时 `716a0619`。**同版开发副本离线预检通过**。本轮仅用编译器、托管录制器、合成档与本地图集；没有运行 Unity 或 Player、出包或读写真档。已交付的五景剑士包和实录不属于本次预检。

- 父本 [WalkJoin](../../game/WalkJoin/progress.md) `.agents/tmp/p4-game-walkjoin/merge-6uaqzqcb/Walk/Project`，2,065 项，清单 `7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7`。
- 本轮 [候选](candidate.sha256) `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`，2,065 项，清单 `e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f`。实际[入口改动 25 项](delta.sha256)，与 [Win15Ready 的逐行差分](../Win15Ready/changes.patch) 字节一致；其旧 Mirror 父本和候选不再适用。Pace 3 项、Summit 14 项、WalkJoin 9 项均[逐件保留](protected.sha256)。已校验 `rollback/Project` 实体文件与此次 WalkJoin 父本全部相符。
- 完整复验在该候选旁的 `qa-rwxorxgm/`；[结果索引](success.json) SHA-256 `cdbcb107ad52d191167db8df68a8e64c858d92d63cb889978f7c978682d66730`。原 `qa-7q04v2cq/` 的组表、资源、菜单、终局两份输出及日志和保护清单均与此轮相同。早期局部测试目录不作整体验收依据。

| 检查 | 实测结果 |
|---|---|
| [编译](groups.json)与[资源](resources.json) | 4 组 1 + 376 + 49 + 10 = 436 份源，0 错，4 条既有 CS0169。1,054 个唯一 GUID，十页入口、五种镇景、199 个 PNG、56 个二进制 PNG、116 个 WAV；7 套角色图集 27 页、21,928 格、3,973 个非空动作帧和 7 套衣装。 |
| [比例染色](pixels.txt) | 直接读取该副本，6 页 3,625 格、595 组衣料、222,975 个染点。290 帧 × 6 肤色 × 2 袖口均可见染色，头脸上 49 行与 J56 一致，透明度不变。空手站立高 108、步行 106–110 源像素；重合成的[同倍率对照图](../../game/WalkJoin/proportions.png)与父本输出字节相同。 |
| [入口和菜单](menu.txt) | `DuskBell / TwinJourney15` 独立目录，默认剑士，F2 名册新建召唤。双职各 274 项，含 17 页签、五景、挑战和轻松跳转、追踪保留、交易仅本地、F3 大厅关闭。另用 [Solo.cs](../Win15Ready/Solo.cs) 实测合成档重开、改键、两职各自活动首胜与去重、旧档哨兵不变、联机与双影奖励拒绝。 |
| [手记](journal.txt) | 4,748 项断言，含 178 个快照，双职 × 常规、桥、钟三路。雾渡夜航与百工灯会经手记追踪、南街阵、候钟埠摆渡牌预选，测试取消、写锁恢复、归档和去重。双影注册失败，不出现在挑战与手记，不可追踪，也无法顶掉已选航线。单机版只测两条可用航线，不能套用三航线父本的断言总数。 |
| [终局](finale.txt) | 各职业 229 套装配 × 两入口，回响和试炼各 18 次重试。未开 P109 手令及轻耗；[矩阵](matrix.csv)、[HUD](hud.txt) 分别匹配 [Extend15 的 disabled 摘要](../../game/Extend15/Summit/comparison.sha256)。 |
| 离线依赖 | 5 个本地包共 6,443 件，另有 14 个内置依赖，锁表闭合。`qa-rwxorxgm/cache.sha256` 摘要 `a4f67e8f…`；本轮生成的清单与[旧版依赖清单](../Win15Ready/offline-manifest.json)字节一致。 |

从项目根运行 `python -B -X utf8 .agents/plans/p4/solo/Win15Walk/prepare.py --existing .agents/tmp/p4-win15walk/ready-ddr9mvch`，每次新建 `qa-*`，以 `PASS` 退出和 `success.json` 为准。省略 `--existing` 可从冻结父本新建副本和回退树；在上述带 `--existing` 命令后附 `--undo` 则从原件重建独立 `undo-*/Project`。保留 Win15Ready 的[编译及缓存依赖](../Win15Ready/progress.md)、本机 Summit 原版图集、WalkJoin、Extend15、Pace15、P35 赤枫行样例及相关录制器。此轮 Python 3.13.2、Pillow 13.0.0、.NET 8，使用本机微软雅黑生成对照图。摘要不符时先定位输入或环境变化，不能沿用旧验收结论。[证据清单](evidence.sha256)相对本目录。

手记使用替代键盘、绘制记录及测试船只，验证入口与结算逻辑，未实玩活动整场。名册绘制、实机步态、Unity 资源导入和双职独立程序均待另行授权验证。本页兼分支交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
