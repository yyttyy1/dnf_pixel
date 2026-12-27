# J02B · 守门人首轮悬铃 · 2026-12-26 上海

**可合入 J16。** 在 J07 独立副本应用 [first-bell.patch](first-bell.patch)，保留 J07 已合入的 J02 撞铃分流和首轮 480 ms 追踪。补丁只动 `Assets/Campaign/Runtime/Combat/BattleSimulation.cs` 的跨相停顿、`Features/boss1/GateBellFight.cs` 和 `GateBellHud.cs`。入口沿用 `ResetBoss1 / StepBoss1 / ShowBoss1`，无需新表、存档、资源或输入。合流编译清单需包括 `Features/boss1/GateBellFight.cs`。用工程相对路径 `git apply --check <补丁绝对路径>` 后 `git apply <补丁绝对路径>`；回退用 `git apply -R <补丁绝对路径>`。若从外层 Git 工作区操作，指定 `--directory=<候选相对路径>`。已检查正反应用。[三个文件 SHA](evidence/changes.sha256) 为原 J07 加本补丁，不含同批其他包。

守门人至 75% 血时，在普通预警、出招空档提前亮金线；按玩家当时脚位向场内偏 46 像素，固定纵深，半血前不选招、不判碰撞。半血后原 900 ms 纯停顿缩至 240 ms，接 480 ms 追踪和完整 720 ms 红线。只有 `C1-04` 悬铃守门人使用短停顿，破势打过半血仍覆盖为真实破势硬直。后续 820 ms 引钟、撞铃倒地 2.1 秒、撞空断阶震、墙侧救援沿用原规则。没有锁血、无敌、堆血、改奖励。

| 隔离检查 | 结果 |
| --- | --- |
| J07 原输入 [72 路 / 288 观测](evidence/visibility.csv) | 首章 72/72 各有一次二相起手，之前均为零。三构筑各 24 路到 90 级、36 笔权益；结果 CSV SHA-256 `4d4c68152af4961efe012a0a44c4e03234ce2d23033001a593af579af80d473b` 与 J07 一致，后三章 216 条观测逐行相同。[规则日志摘录](evidence/rules.txt) |
| [首章 92 场](evidence/rooms.csv) · [411 招](evidence/moves.csv) | 另跑三构筑 × 三路各一次，9/9 真实 `gate_wall_charge`：272t 金线预示条件成立，444t 半血、482t 跟踪、547t 锁、650t 启动、651t 首扫、660t 命中、672t 击杀。原击杀时点不变。120 Hz，含顿帧。|
| 两档武器 × 三路 | 主动引钟 6/6，539t 锁、625t 起冲、664t 撞铃、915t 恢复；两侧贴墙对齐 12/12 只撞铃，未对齐 12/12 只撞墙救援，写档回读通过。走位避冲 6/6、避断阶震 6/6、破势中止 6/6、修钟改 V 中止 2/2、跨半血 6/6、站桩败退与 R 复现 6 对。|
| 速杀 | 暮铁长剑把追斩留到半血，3/3 路在 545t 锁后、584t 击杀，未出招。一级旧剑同打法 641t 击杀。另有开场尽早追斩 9/9 正常胜利。|
| C# 9 | J07 Windows 程序集引用和宏，Roslyn 联编含 HUD 共 130 个 Runtime 文件，无错误，旧 `M4Game` 三个未用字段警告。|

`D:/dnf` 执行 `python -B .agents/plans/p4/next/J02B/check.py` 跑原 72 路；追加 `--focus` 跑首章专招、`--compile` 联编。J07 `built-input.sha256` 摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`，逐一核对所复制输入；使用 J07 回放相同的胸甲下单时点及改键。全矩阵不插桩；定向组复用 J02 临时观测器，在真实冲锋扫掠、铃截停、锤击入口取样。原始目录 `.agents/tmp/p4-j02b/` 下依次 `case-kwj9c266`、`case-x4ex2pu3`、`case-y9c09ol2`。

以上只验合成档离线规则与编译。实机画面、静音与低帧率可读性、真人手感留后续统一体验；未启动 Unity/Player。此包交龙合流，未改共享源码或提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
