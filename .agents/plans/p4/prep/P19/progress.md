# P19 · 双钟远征跨包回环 · 2026-12-26 上海

**开发预接线 30/30 通过。** `D:/dnf`，`master@0ae590c`，本次只写 P19 与 `.agents/tmp/p4-prep-p19/`，未提交。终版记录 `run-bq8wfms9`，含 P17 首胜返场调整。供 J30/J31 在 J26 后重放；未启动 Unity 或 Player，无实体双机、真人或发布证据。

## 如何复验

工程根执行，需本机 Python、Git、.NET 8、J23 的离线 Windows64 编译引用；每次新建 `run-*`，`TEMP`、`APPDATA`、`LOCALAPPDATA` 和合成存档均限定在新目录。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P19/run.py matrix
python -B -X utf8 .agents/plans/p4/prep/P19/archive.py
```

第一条重编并重跑；`base` 只验战役基线，`runtime` 只合编运行层，`build` 加驱动编译，`smoke` 只验剑召/剑房五组；`--case drop` 等可选单个工况。不存在所需文件时显式阻断。第二条只核包内封存证据。重签时 `archive.py --freeze run-新目录名` 才从新全矩阵核对原始源文件、各席日志和 42 份 `.win`、84 份 `.ack`，写入本包并读回。局号每次生成，TCP 收发也有调度差异，应比对席位结果与顺序，不要求两次 CSV 逐字节相同。

## 输入与应用顺序

1. [run.py](run.py) 读取 J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 清单，逐项验真后只复制战役、角色源码和 `Campaign.json`。按 J25 主补丁、Skills、Trial、Echo、Guide 依次应用，再对照已锁 J25 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d` 的对应条目。只套 J22 `LanPeer.cs` 差分，再套 P13 `TrialHooks.patch`。J26 若已有对应内容不重套；先改基线与校验清单再跑。
2. 合并 P13–19 各自 `Runtime/**/*.cs` 及 P18 `Adapters/RaidHudAdapter.cs`，同一 `DnfPixel.Campaign` 程序集，189 个源 Windows64 C#9 离线编译通过。另将角色源、P13 RaidPilot、P14 ExpeditionLoop、P15 ExpeditionFixture、P16 RaidProfiles 和 [双端驱动](Checks/Driver.cs) 纳入 .NET 8 验证，195 个源通过。均只有原战役 M4Game 三处 CS0169。不要将 Checks、Validation、Verify 编入游戏。
3. [ExpeditionSession](Runtime/ExpeditionSession.cs) 在 P14 `Listen` 前绑定，固定席 0 房、1 客，按名册绑定独立的玩家与角色 ID，版本及规则号由调用方提供。P16 只传构筑，房主验证；P17 按原票和发送席裁决双席准备、阵前、加载、抵达、北门、退出与重试。开战时重算并锁两席，换局清键。房主从 P14 每 120 Hz 消费 [按键掩码](Runtime/ExpeditionIntent.cs)，方向、持续按住与单拍分离，F/G/H 只传槽位，P13 只跑一份。短断保留同局、同资源，重连只重新到图，不重建战斗。
4. [ExpeditionView](Runtime/ExpeditionView.cs) 仅下发本席地图票、槽位和个人凭据，共用战斗快照。客机 `SnapshotReceived` 中调用 `FromGuest`，首个战斗帧 `BindGuest` 锁本机整备，短断保留；战后或退房释放。P18 `Draw` 接本地 HUD 与键位。P15 房主先写双席胜利，写失败不发凭据、每秒重试。个人 `Claim` 持久化后 `Confirm` 回传原凭据，首胜交班按已写的局号判断。共享世界修桥作为大厅额外交付用例，不作终局门槛或掉落。

## 实测与缺项

[30 组矩阵](evidence/matrix.csv) · [1,908 条双端轨迹](evidence/trace.csv) · [编译与回环输出](evidence/result.txt) · [205 项输入](evidence/inputs.sha256) · [证据清单](evidence/manifest.sha256)。输入 SHA-256 `d5d668cbfa89bd2c78fa024047b5d911e4be772e6927d5b12875fade867d02c9`，证据清单 `204ea95df47366a8358013de1350258d0e17a0f261f972c04397c5978d9485df`。每种工况均为双剑、剑召、双召各互换两人身份与房主；两个独立 50 级合成档，预设 A/B 随人走。

| 工况 | 通过 | 实际覆盖 |
|---|---:|---|
| 直连 | 6/6 | 本机 127.0.0.1 TCP，固定步进，房主发 20 Hz 快照 |
| 120 ms RTT | 6/6 | 双向真实回环字节中继，虚拟时钟单向排队 7–8 拍 |
| 抖动 | 6/6 | 基准 120 ms 往返，单向 ±35 ms，FIFO 实测 3–12 拍 |
| 短断 | 6/6 | 各战中、客机写前、写后未确认各断一次，共 18 次恢复；6 次房主记账目录被占用，两席无票，解除后同局成功 |
| 反复返回 | 6/6 | 每组 3 次胜后回到主城大厅再集结，首胜落交班处 (720,728)，后续落阵外 (782,602) |

30 次首拍超时败退均无凭据，双方确认另起新局；42 次获胜双端均见完整六阶段、各两次换岗与正伤害，终帧逐字段对照。60 次个人首胜、24 次跨局只确认，双端重读 84 次均为一份结局；每组两人请求同世界修桥只扣房主一根绳，共 30 根。708 次 HUD 命令产出。轨迹列出地图、落点、局号、按席阶段、最后处理与已收输入序号、终局、领取键。双方序号随在途快照允许有差距，不把还在传输的按键计作已确认。

同进程双端，P13 测试输入各自读本席快照，实际经 P14 传输；地图到圈与加载成功由命令代替，未实走 J43 场景。没有覆盖三四人、真人按键、分机网络、系统级丢包、Unity 画面与手感；本组未触发倒地救援。单人、练习零权益、错版拒绝、失焦、异常换图与房主退出见各包专项，待下游同版复验。正式接入须连接真实名册、键位、近身检测、加载和开关房生命周期。回退：丢弃本次独立 `run-*` 即可；下游移除 P13–19 增量、撤回钩子并恢复合入前副本，不覆盖真实档。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界仅在本包留交接。
