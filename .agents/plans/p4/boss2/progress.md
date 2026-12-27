# C2-04 铜轨中枢 · 铜轨督工

2026-12-26 上海，D:/dnf，策划 4.0 / boss2。本包供主会话合入；冻结基线 `.agents/tmp/m4-sound-win64/Project/Assets`，不写共享工程和玩家档。

接入：将 [MineEncounter.cs](Replace/Combat/MineEncounter.cs)、[MineCues.cs](Replace/Adventure/MineCues.cs) 分别替换 `Scripts/Combat`、`Scripts/Adventure` 同名文件；[ForemanHud.cs](Runtime/ForemanHud.cs) 与 M4Game 同程序集。`FightHud()` 末尾直接调用 `ShowBoss2(game.Battle);`。1280×720 顶栏下提示、键位映射、迷你纵深条与地面交叉轨预警。`mine_vent` 由战斗实例持有，不改配置和存档，沿用 EnemyWarning / EnemyAttack / WallStunned 信号。角色图见 beast2，动作映射由 monsters 对接。

1. 上/下道岔分别在上轨或下轨设一枚铜栓。引督工靠近金标；锤圈盖住铜栓时它亮绿，移动侧闪，或以回风守抵挡。完整落锤才砸断链条：护卫失去保护、停 1.84 秒，督工反震 111 点并开炉 2.5 秒。也可用破势提前打断落锤，保留铜栓到下次。
2. 半血过载，护链失效。落锤后第一次泄压根据玩家所在轨选内/外阀，之后交替。预警 960 毫秒后只判一次；读白线走出叉纹，或留在热轨跳过冲击（脚底高度 ≥12）/正面精挡，反震 148 点并开炉 2.22 秒。普通格挡减免但不反震，背对无效。落锤被打断则没有后续泄压。

设计参考方向：2021《像素勇士传说》自由模式的手动走位、安徒恩能源阻截站的错位诱招后输出、巴卡尔三龙的跳震与危险区收益。矿栓、护链、反向热轨均为本项目原创逻辑。

从工程根运行 `pwsh -NoProfile -File .agents/plans/p4/boss2/Checks/Run.ps1`：120 Hz 真实按键模拟通过双路线诱砸、锁定后转向、后排断链、破势、内外阀 36px 边界、跳跃、普通挡/精挡/背身、空站败退与重试复位。复用 M4 BattlePilot 和矿坑报告中的两路、三构筑、两档肩甲的生命/攻击/减伤数值；不载入完整存档，0–200ms 开场偏移共 156/156 通关、182 次泄压警报，最低余血 175.3。`pwsh -NoProfile -File .agents/plans/p4/boss2/Checks/Compile.ps1`：Unity 2022.3.62f3 Roslyn 全量冻结脚本加本包和调用点编译通过，仅旧 M4Game 三项未使用字段警告。图标 8 组行宽已核对。未开 Unity/Player；合入后实机视距、画面遮挡、声音与真人手感待测。

token 用量或压缩阈值不可读取，无法精确判断 90%。本文件为独占区交接。
