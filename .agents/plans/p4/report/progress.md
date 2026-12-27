# 34 · 战斗反馈与战败复盘

2026-12-26，`D:/dnf`。只写 `report/` 与 `.agents/tmp/p4-report/`。`Runtime/BattleReport.cs` 和 `Runtime/ReportHud.cs` 一并接到 M4Game 同程序集。

- 在创建 Campaign 后 `game.Signal += ObserveReport;`，与已有监听并存，不能用 `=` 覆盖。每次 Update 走完 world.Frame 后 `TickReport(Time.unscaledDeltaTime);`。`FightHud()` 末尾和 `ResultMenu()` 开头各 `DrawReport();`，使用现有 1280×720 GUI 矩阵。自动跳过暂停、失焦、练习及终局独立试炼。
- Hit 事件未逐怪标出伤害，且 PlayerHurt 仅给减伤前数值。按目标实扣生命差飘字，敌金我红，同一目标 130ms 内连段合并。连击按命中脉冲计，1.65 秒内续击，受击或超时即断；精准防御、打断、撞钟、断链等另给反馈。重试替换敌群数组或换战斗对象即清空。只读信号和战斗快照，无写档、改时钟或主动抽取事件队列。
- 留出各章机制栏。第二章督工的专用提示横跨两角，连击和防御向下挪 67px 让出轨道图。数字避让高位首领头部和跳起的剑士。战败后在重试按钮下方展示最后来招、受击、最长连击、破招与精挡，给该招应对办法，使用当前映射。四章原本 18 个招式 ID 与铜轨泄压、逆时回刻共 20 个 ID。

复测：`pwsh -NoProfile -File .agents/plans/p4/report/check.ps1`。以 `m4-sound-win64/Project/Assets` 为基准，16 关自动输入观测到 129 次输出与 43 次减伤后扣血；核验伤害飘字触发、敌盾、精准防御、破招、连击超时、同实例重试清空和 20 个招式建议分支。Unity 2022.3.62f3 Roslyn 连同上述三处接线和 B 全运行源码编译通过，仅 B 的三个原有未用字段警告。未启动 Editor/Player；新首领机制用代码对照和招式 ID 分支检查，未在整合版实打。实机字形、遮挡及手感待主会话合流检查。token 用量或压缩阈值不可读取，无法精确判断 90%。
