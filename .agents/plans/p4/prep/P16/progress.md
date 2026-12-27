# P16 · 双钟远征入场构筑 · 2026-12-26 上海

**预制交 P19，G10 仍等 J26 同版。** J25 锁版离线联编 1,111 项通过；[52 组面板](Evidence/j25/panels.csv) 逐组核单人、本机房主席、客席和原 `TrialRoom.Enter`，全部相同。其中 18 份来自 [G09 同版实结](../../next/G09/J25/progress.md)的合成档（双职 × 追击/守势/回能 × 普通/桥/钟）。90 个[拒绝样本](Evidence/j25/reject.csv)均未占席。未启动 Unity、Player 或网络，未读玩家档，不代替 J30 联机、设备或真人验收。

| 三套基线 | 剑士 · 120 Hz | 召唤师 · 120 Hz | 取舍 |
|---|---|---|---|
| A 追击 | 普攻接追斩，首追命中到下次判定 254 拍，首追挥空 361 拍 | 火狐追令命中剩 216 拍冷却，挥空 336 拍 | 冷却 ×0.7，命中返 1,000 ms；34 点脉冲后余 59.2 HP，另两套余 66。逐风 −15 HP 已归一，承伤 +20% 仍在 |
| B 守势 | 精挡后破势 40，另两套 20 | 精拦后首次截令 46，另两套 23；付 25 MP | 不返追击冷却，高低血手击均回 8 MP |
| C 回能 | 高血普攻回 22；70 HP 仍回 22，69 HP 回 14 | 高血手击回 22，受脉冲到 66 HP 后回 14 | 无追击返还、精挡增伤，守住血线才吃满 |

[实按记录](Evidence/j25/actions.csv) 用真实 `TrialPlayer` 时间轴及定点命中回调、`TrialCaster` 和 `SummonGear.Attach`。剑士两击间隔含出手时机和顿帧，召唤师列为发令当拍剩余冷却，不能跨列当成同一量。三套各实放三宠合击，3 条伙伴命中只触发 1 次合击，手击、精拦、追令等 32 条信号每条重送一遍，重复收益均为零。每席分别建战斗实例和观察者，禁止复用另一席的手令账。七种图样逐个翻面、恢复，双反面叠印片后 A 追击封顶 1,200 ms、承伤 +30%，B 精挡封顶 100%，C 两类回蓝加值封顶 8/12。配装用 `FixedOutfit` 核心件，套名本身无效果；实结档额外穿戴其他部件，数值见 G09 行。

## 接线与回退

1. J26 后在独立副本把 [RaidBuildLock.cs](Runtime/RaidBuildLock.cs)、[RaidBuildWire.cs](Runtime/RaidBuildWire.cs) 放入 `Assets/Campaign/Runtime/Expedition/`，同一战役程序集，复用内部 `CampaignTables`、`FixedOutfit`、`SkillLoadout`、`EchoLedger`，不改表或存档。`Checks/` 只用于联测，P19 可单取 [RaidProfiles.cs](Checks/RaidProfiles.cs) 的 `RaidProfiles.Create(shared, "summoner", "A")`。
2. `new RaidBuildLock(shared, rulesVersion, runId)` 每局一份；shared 是未投影的 `ProgressionCatalog`。P14 先校验局号、游戏和规则版本，用稳定玩家 ID。单人或本机用 `TryEnter(seat, playerId, rulesVersion, profile, out entry, out reason)`；远端用静态 `RaidBuildLock.Pack(profile)` 后房主 `TryEnterWire`，第四参数换字符串。拒绝时返回 false 和原因，保持未入席；发端打包前处理无效角色档。0 为本机房主、1 为客席，单人只占 0。同席同身份同串重发返回原对象。
3. 按职业 `SummonGrowth.Project` 后读 `CampaignTables.Rules[0]`，每席核 50 级、`clear:C4-04`、`c4_c04_boss`、`c4_q05_close`；按 `ProfileCodec.Validate`、`ValidateProgress`、`CombatBuildFactory` 检查三预设、十二槽、已学/装配技能、阶数与许可，覆盖 HP/MP/攻击倍率/减伤为 100/100/1/0。只收有界构筑描述，最大实测 2,388/10,000 字节，不含战斗面板、金钱、种子、姓名或整档。`Fingerprint` 是一致性摘要，不证明对端本地存档历史真实。
4. 需要锁本地整备时，在本地游戏线程为已入席角色 `BindLocal(seat, service)`，失败就取消。每端各管自己的服务，复用 `ActiveAdventures`；实测换装、换预设、技能、精炼均被挡，合成档磁盘字节不变。P17 确认候钟埠北院到齐，再 `Seal(1)` 或 `Seal(2)`，成功才把各席 `ClassId`、`Build` 克隆传 P13 `EraserRaid`。`Skills` 是 F/G/H 锁定快照，按 J25 终局只用基础招。练习不接此正式入口。
5. 短断继续持有锁和战斗，`TryResume(seat, playerId, runId, fingerprint, out entry)` 核原席；禁止从初始面板重置 MP、冷却、契约、手令或战斗状态。P14/P19 负责恢复当前快照。取消、退房、房主离场时 `Dispose()` 释放本地锁；重复释放有效，旧局再入拒绝。回退则移除这两个新增文件和对应调用，恢复 J26 隔离副本，原档无需迁移。

## 同版复验

`D:/dnf`，Python 3.13、C# 9/.NET 8、Unity 2022.3.62f3 离线托管引用。只读候选清单，逐文件校验实际消费的源与配置，复制到 `.agents/tmp/p4-prep-p16/` 新目录；执行后复核输入未变。两版仅 M4Game 既有三条 CS0169。

```text
python -B -X utf8 .agents/plans/p4/prep/P16/check.py --stage j23
python -B -X utf8 .agents/plans/p4/prep/P16/check.py --stage j25 --g09 full-6qbfkcac
python -B -X utf8 .agents/plans/p4/prep/P16/check.py --stage j26 --sha256 <已确认五目录摘要> --g09 <同版G09目录名>
```

- J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`，`j23-ck2gblsv`，599 项，[174 个输入](Evidence/j23/inputs.sha256)、[输出清单](Evidence/j23/evidence.sha256)。23 行中剑士 17 组同原试炼；召唤 6 组为满级合成数据的预投影，伙伴只用普通战斗定点靶，`J23-gated`、`-1` 表示该版无召唤终局，未验其回响和后章。
- J25 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`，`j25-945ltrd3`，[194 个输入](Evidence/j25/inputs.sha256)含 167 份候选代码及 18 档指纹、[输出清单](Evidence/j25/evidence.sha256) 摘要 `65629aca24a40ffb35513f87e93bf32cab8909c48f41297c9b4b5419c57112f6`。G09 复跑可改同版 `full-*` 目录，校验前后清单及 `run.sha256`；省略 `--g09` 仅跑独立夹具。G08、J25/Skills、Trial 实际接口按上述代码清单；[G09 运行输入](../../next/G09/J25/run.sha256)核同版。首稿错职变体改中了同名配方，已从载荷去掉无关配方并用实际武器字段复测。
- `master@0ae590c`，未提交，仅写本包和约定临时目录。token 用量或压缩阈值不可读取，无法精确判断 90%；交接限本包。
