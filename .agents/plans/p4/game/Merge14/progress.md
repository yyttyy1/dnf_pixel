# Merge14 · 双职城景、百工灯会和寄售 · 2026-12-27 上海

`D:/dnf`，`master`。下游请复制 **`.agents/tmp/p4-game-merge14/join-35w1p2lm/Market/Project`**。两层均已冻结，均为离线开发本。只改 `game/Merge14/` 与 `.agents/tmp/p4-game-merge14/`，未改上游、根工程、成品、真实档或 Git；未启动 Unity 或 Player。真人键鼠、实际画面与两台设备的局域网待验。

| 层（相对 join-35w1p2lm） | 完整清单及 SHA-256 | 本层净差分 | 复建及实测 |
|---|---|---|---|
| `Hub/Project` | [1,905 件](Hub/candidate.sha256) `1c7e36b94e4a4915b5e2693d37d7ace4fa95f6669d8b2be3a9cf0679a7c0a9c4` | [69 新、15 改](Hub/delta.sha256)，973 个 GUID | [增量包](Hub/overlay.zip) · [代码](Hub/changes.patch) · [实测](Hub/checks.txt) |
| `Market/Project` | [1,917 件](Market/candidate.sha256) `460f6e547e82792cf73b6023fb9e958b277c7bf9127ed3d785ef049bb113d617` | [12 新、5 改](Market/delta.sha256)，979 个 GUID | [增量包](Market/overlay.zip) · [代码](Market/changes.patch) · [实测](Market/checks.txt) |

## 合入内容

核对 [V13](../V13/candidate.sha256) 1,769 件 `c937cfff…`、[V14](../V14/candidate.sha256) 1,836 件 `b13a654c…` 与 [HubJoin](../HubJoin/candidate.sha256) 1,838 件 `e4a99db3…` 的方案清单、临时清单和文件实物。以 V13 作共同祖先，把双职 UI 增量接入 V14，不依赖剑士版入口。双改文件逐处处理：

- `CampaignHud` 保留灯会公告、职业名、引路、技能装配、任务手记及结算；`CampaignTown` 同时走选路、委托、接取巡灯和退出清理。`M4Game` 保留支线读写 14、城景偏好、失焦取消报价、夜航和合奏。`ProfileCodec` 外壳 v7；`ArchiveFence.ReaderVersion` 14。
- `TownCanvas` 风格选择器用 960×540 大图，试换底图时保留当前角色的花灯；公告栏用 576×324 小图，在已应用底图上试换花灯。不提交预览时不持久化。`ResidentStreet` 保留青棠节装绘制和桂婆婆商店。`town-style-v1.txt` 跨角色共享，角色的航灯、花灯和节装分别保存。
- 第 2 层接 [Exchange](../Exchange/progress.md) 和 [ExchangeJoin](../ExchangeJoin/progress.md) 各三份源码与 meta。只对第 1 层 `LobbySession`、`M4Game.Trade`、`TownHub`、`TownAtlas` 和 `M4Game` 应用五个接点；反向接线与原件相同。单机拍卖 `O`、邮箱 `L` 沿用角色钱包。双人从交易 `T` → 联机寄售进入页 187，按房主和队友分档，保留在途单；练习 `L|1|` 和寄售 `M|1|` 分开。

## 复建、回退和验证

在根目录运行。[assemble.py](assemble.py) 默认只需本包和 V14 工具、清单、`Project`，可指定 `--base` 指向复原的 V14 `Project`。`--from-sources` 另需三个冻结目录、两组寄售脚本。[verify.py](verify.py) 依赖 .NET 8、本机只读托管引用及上游 V13/V14、HubJoin、UI、P31/J16、J30 和预制回放夹具，测试只在层旁的 `qa-*` 创建合成档。替换下面的 `join-35w1p2lm` 可验新建的目录。

```powershell
python -B -X utf8 .agents/plans/p4/game/Merge14/assemble.py
python -B -X utf8 .agents/plans/p4/game/Merge14/assemble.py --from-sources
python -B -X utf8 .agents/plans/p4/game/Merge14/verify.py .agents/tmp/p4-game-merge14/join-35w1p2lm/Hub
python -B -X utf8 .agents/plans/p4/game/Merge14/verify.py .agents/tmp/p4-game-merge14/join-35w1p2lm/Market
python -B -X utf8 .agents/plans/p4/game/Merge14/assemble.py --undo .agents/tmp/p4-game-merge14/join-35w1p2lm/Market
```

增量回放 `join-zmou08sj` 和来源重建 `join-j7ov1ugm` 的两层完整清单、差分清单、代码差分与 zip 均逐字相同。`undo-hg3ixx5k` 从第二层另建第一层再还原 V14，实物分别匹配 1,905 和 1,836 件。回退工程不降级写档；应保留双人档和待发指令，旧版只打开迁前完整目录。可共享的 [14 件证据](evidence.sha256) 摘要 `06e93fb4d1f1dace1b46fd6969cdb96531eca5f864484fabc32f7676564626cf`。

- 两层离线四程序集分别编译 1/329/49/10 与 1/335/49/10 份源文件，各仅原有 4 条 CS0169。双职托管页面回放首层 242+245 项、第二层 248+251 项，涵盖引路、角色、背包、任务、商店、分解、拍卖、邮箱、交易、战斗结算及技能 K、F2/F3、改键冲突、换景失败恢复、第二层寄售返回和切页清理。
- 每层技能手记 626 行与 V14 一致；8 档夜航 16 趟各 93,339 断言，重载、锁档恢复、双线与 V13 矩阵一致。灯会 12 趟各层 4,258 断言，两种次序、三种战果、解锁、锁档重试、切角色和 06A 缺失回退通过，路线与 54 项原图层记录仍与 V14 一致。[五景矩阵](styles.csv) 两层逐字相同，覆盖 2 职 × 3 路 × 3 结局 × 3 花灯状态 × 5 底图；[灯会夹具](LampBoundary.cs) 检查大/小图位置、叠层、实街选图和换景前后角色档字节。只记录绘制调用，未实机渲染。
- 每层用 V13 生成两位 50 级角色，三槽和 J 绑定保留，一位已有航灯一位待领取；锁写阻断升级，重试生成迁前备份，补发后重开不串档。未写回的 v6 与已写的 v7 在支线 14 目录共存，两份 `.v6.original` 与迁前对应主档逐字相同。V13 拒绝新版目录，原 V14/v6 也拒绝同标记的 v7 混合档，拒绝前后无改写。迁前目录由 V13 成功重读。
- 两层单机账本 104+6、经济 288、拍卖样本 40,000 通过。第二层同机 `127.0.0.1` TCP 分别三进程验证托管 77 项及房间 78 项。买入 2 矿扣 18 后断开，重连不重复扣付，卖家领取并撤余单；反向买木、领款、NPC 购货后双方 100/64。切换角色和搭档、单机档逐字不变、旧练习握手通过。

## 后续合并点（仅静态核对）

1. `V15` 以 V14 为父，当前 101 项增量与第二层同改 `CampaignHud`、`CampaignTown`、`M4Game`、`QuayHud`。保留技能、手记、引路、花灯、失焦与寄售释放；支线升 15 需同步三个启动点和 `ArchiveFence`，存档外壳继续 v7。
2. `SkinJoin` 角色层同改 `CampaignHud`、`M4Game`；居民层同改 `M4Game`、`TownAtlas`、`ResidentStreet`。按[说明](../SkinJoin/progress.md)走 `residents(p, True)` 的七槽逻辑，让 `LanternView.StreetImage` 选择 06A 后再解析 Mod，保留桂婆婆商店、切页清理和缺图回退。
3. `Party` 16 项和本次净差分无路径交集，但与 V15 同改 `ExpeditionHall`、`ExpeditionSession`、`QuayPanel`、`ExpeditionSeat` 且四项指纹均不同。须按共同祖先合并；大厅、E2 与规则版本一致，保留 `LobbySession` 的独立寄售回调。三组均未写入或实装。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在此留交接。
