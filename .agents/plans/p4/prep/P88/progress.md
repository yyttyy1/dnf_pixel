# P88 · 从 J30 累计到 V15 的隔离组装

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。交龙、P91、P93、P105、P108。**新只读输入** `.agents/tmp/p4-prep-p88/close/Project`，父级 `candidate.sha256` 共 2,637 项，SHA-256 `c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446`。旧 `full/Project` 和 `preview/Project` 仍供原消费者复查，不能将旧结果换标。新稿相对 `full` 的 `c42dcda164f8c229d4d510bc5ba81b89eab49f353f25c13c19be7a6e42cef0b4` 新增 `MirrorFocus.cs` 及 meta，更新 `MirrorVisit`、`WorldDriver`、`MirrorHallDesk`、`MirrorPairEntry`、`ArchiveFence` 和 `ProfileStorage`，其余文件摘要相同。

## 接法与回退

从根执行。要求 Python 3.12+、Pillow、.NET 8、项目原离线 C# 9 引用、J30 及本批预制包。第一条已核过本次 8 份清单、2,753 个完整回退对象和恢复副本；后四行示例为新建副本完整复建，`again` 和 `rollback14` 须未占用。`Project` 路径都在 P88 私有临时区。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P88/audit.py .agents/tmp/p4-prep-p88/close/Project --restored .agents/tmp/p4-prep-p88/close-back14/Project
python -B -X utf8 .agents/plans/p4/prep/P88/build.py --modes --extras --out .agents/tmp/p4-prep-p88/again/Project
python -B -X utf8 .agents/plans/p4/prep/P88/verify.py .agents/tmp/p4-prep-p88/again/Project
python -B -X utf8 .agents/plans/p4/prep/P88/linked.py .agents/tmp/p4-prep-p88/again/Project
python -B -X utf8 .agents/plans/p4/prep/P88/build.py --restore .agents/tmp/p4-prep-p88/again/V14.sha256 --out .agents/tmp/p4-prep-p88/rollback14/Project
```

- [build.py](build.py) 默认只读 J30；`--project` 也可传同指纹 J30、P78 或 P80 工作源，后两种从相应阶段起步，不会生成更早的清单。`--modes` 在 P78 → P80 后装 P79、P81、P82。`--until 13/14` 可止于该版，止步时省略 `--extras`。`--maps-only` 只作局部诊断。全链验收脚本 [audit.py](audit.py) 要求从 J30 开始并开启 `--modes --extras`。
- [join.py](join.py) 在 P80 后只装一次 `common(project,13)`：P56 牌和五门、P30/36/74 档案与远征迁移、P57 纪念和换角保护、P72 插页/灯/名牌。保留组队准入、四精英与待领门控。接 P83 夜航；`bump(13,14)` 同步迁移、首建和 `game.Sides` 三个版本位，接 P84 灯会；`bump(14,15)` 后只调一次 P85 `apply`，含 P48/64、P50/69、P86（含 P49）、P87、道场及失焦处理。`--extras` 在终点接 P89（含首胜确认）和 P90。上述接口均需未冻结的私有副本，禁止重装。P91 可选外观及 P95/P108 另走独立副本。
- [82 项关键输入](inputs.sha256) 相对 `.agents/`，清单摘要 `a887ae20d6e1ad583755f860704e1f043491cd84651791e0a46b60ccaa31f151`。完整五树逐阶段 SHA-256 见 [stages.sha256](stages.sha256)，该文件摘要 `176fcf620e315dc7d2ed72309df9a69fb52405ed94c967dfe8102b81de212b7a`。各阶段清单与按内容存储的 `objects.zip` 都在 `close/`，对照候选父级清单后才读。回退任一阶段用 `--restore <阶段清单>` 到全新目录；保留新版档案、账簿和未领凭据，旧读档器只用独立目录内完整的对应迁前副本，禁止使用 `.partial`。V14 及以前的中间快照未装 P89，不能用其打开 V15 档。

| 阶段 | 文件数 | 清单前缀 | 实测 |
| --- | ---: | --- | --- |
| J30 → P78 → P80 | 2235 → 2292 → 2365 | ca5f03dd → f02288c7 → db4641b2 | 五树逐级匹配原锁定输入 |
| V12-Modes → Common13 | 2373 → 2399 | 128530d2 → a1ec6ad7 | 先扩展模式，再装公共层 |
| V13 | 2485 | e8d72b38 | 273 源编译，1 图注册 |
| V14 | 2552 | 1a3c3067 | 287 源编译，2 图注册；另从对象包还原 `close-back14`，复编并重核同摘要 |
| V15-Archives | 2637 | c5a7d38a | 311 源编译，3 图注册，三组音效和 1369 个独立 GUID |

## 同一累计指纹的复验

各次运行库编译只余 M4Game 原 3 条 CS0169。以下为本包在 `close` 指纹上的实测，原始日志路径相对 `.agents/tmp/p4-prep-p88/`。探针只在另建临时目录编译，回放前后复核候选字节。

- [verify.py](verify.py) + [Replay.cs](Replay.cs)：`replay-zxgnkbgj/replay.log`。P56 适配三套真实控制器入口，雾渡掩码返埠、巡灯两种先点及退出、演武完整与三段练习起步；重复登记、嵌套、坏掩码、未核联机、异常后再进、五门和南阵往返与牌断路、8 种纪念组合换席。小探针另有 JSON 反序列化字段 CS0649。
- [linked.py](linked.py) 逐项核对清单后复用驱动，三项分别以 `--only mirror`、`--only journal`、`--only saves` 运行。P85 `linked-5vqelrzj/Mirror/Project/play.tsv` 双职 252/252，道场三练、完整单人、失焦、写锁、回看与退出重载，输入和绘制用记录器。P90 `linked-2ctyycfg/Journal/results.txt` 2,272+778=3,050 项，与原结果逐字节相同：四精英、人物与三路、手记七项、导航、锁写及取消。P90 的航线用验证访问器，日志中 J26 为沿用标签。
- [Archive.cs](Archive.cs) 在同一 V15 源码上读取 P89 原合成档，`linked-2e0jc7rv/Archives/Project/run.log`。V11/12/13/14 各自直升、V15 和 Jump15 同版重开，两席主线、手记和纪念无串档；四套迁前备份逐文件等值，V13 待领在 V15 恢复，V15 与 Jump15 模拟目录升级 v16 后旧会话两席均拒写。

仅隔离预制，双人 `MirrorPair.Available()` 默认关闭。未在本指纹跑双端 TCP、完整夜航和巡灯战斗矩阵、实机、Unity/Player、真人、实体双机或发布验收。仍按 [正式依赖](../../journey/future/links.csv) 逐版重验。无根工程、上游和其他包改动，无提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
