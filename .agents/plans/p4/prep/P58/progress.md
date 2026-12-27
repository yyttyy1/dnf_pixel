# P58 → C1-N · 远征首差定位 · 2026-12-26 上海

**12 个合成向量 × 房主席 0/1，24/24 通过，306 项观测一致。** [逐项结果](evidence/trace.tsv) · [编译与运行](evidence/result.txt) · [223 项构建输入](evidence/inputs.sha256) · [包清单](evidence.sha256)。本轮 `run-v5obm4ew`：Windows64 C# 9 离线编译 211 源，.NET 8 驱动共 220 源，只有 M4Game 原 3 条 CS0169。合成档 44 份，14 份战果、28 份确认。没有据此确认首发故障。

在 D:/dnf 执行，首条跑全部，第二条只跑指定最小路径，第三条校验归档并注入三种记录偏差。每次在 `.agents/tmp/p4-prep-p58/` 新建私有目录。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P58/run.py
python -B -X utf8 .agents/plans/p4/prep/P58/run.py --case after-save --host 0
python -B -X utf8 .agents/plans/p4/prep/P58/verify.py
```

| `--case` | 断点与实测 |
|---|---|
| `old-client` / `old-host` / `table` / `seat` | 0.8 与 0.9 版本标签双向错配、同配置原始字节不同、房主席不一致。两端同因拒绝，0 帧、0 开局、档案不变。 |
| `late` | TCP 同房换局再重连，E2 解码入口保留新序号，只替换旧 epoch、round 或 RunId。I 输入、Q 指令、S 快照共 18 次拒收，随后新 I/Q/S 正常。 |
| `shared` / `owner` | 两轮双席同帧修桥，只扣起始世界一绳。互用对方票或存档、写前确认均拒绝。 |
| `before-win` / `after-win` / `after-save` / `reopen` | 独立 J29 事务夹具：提交前失败无补造，练习与失败无票；一席已确认、另一席档锁或确认锁，重建账本重读原档，原票只发一次；新局旧确认无效、跨局不重发。 |
| `live` | J28 席位接 P19、RaidPilot 走剑召战斗，双房主各胜一局。房主写账阻塞、下票未领、个人已写未确认各断线重连一次。每局开战一次，重传 `AlreadyCompleted`，两人均从 `(720,728)` 回镇。逐档去掉首胜键和结局标志后，v6 载荷与开局前一致。 |

**定位**：[ReplayTrace](Runtime/ReplayTrace.cs) 按 case、host、step、seat、stage、probe、expected、actual、target、outcome 输出 TSV。`host` 和 `seat` 都指固定角色席。首差即停并给出重跑命令；独立比对用 `run.py --compare <同选择的trace.tsv>`，子集带相同 `--case`/`--host`。实测三条故障记录并截去末行，均报更早的首差：`old-client/0/2 → Hello`、`after-save/0/10 → Resume`、`late/1/16 → Apply`，退出码 1；正常全量返回 0。定位指向检查边界，需结合实际证据确认根因。

**接入与回退**：[run.py](run.py) 锁 J26 `e5583e76…7f00e` 清单，只复制、复算所用输入。P19 `Seats.patch` 一次，先核 J29 六项，再套 J28 适配器所需 G10，核 J28 220 项输入及 4 份运行源；战斗用原 P13 TrialHooks。构建输入摘要 `8457bbf0e807aa4da2bf97a0e363d65667ac2ed6755518795a0083107dc36878`。J35 冻结后 C1-N 在新隔离副本切换同版输入，复用 Checks 驱动和 ReplayTrace 对比；已含接线不得重贴。回退丢弃私有副本，保留原基线与迁前档。

同进程 127.0.0.1，旧包为解码入口注入，重启为对象重建，未测试旧二进制、进程强停、J30 同版、J31 矩阵、实体双机、真人及 Unity/Player。`D:/dnf master@0ae590c`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
