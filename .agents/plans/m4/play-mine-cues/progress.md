# M4 第二章 · 矿区战斗提示隔离包

2026-12-25 19:51 上海，`D:/dnf`，`master` @ `ffbfc53`，未提交。按版本计划 §6.1、6.2 做后排优先与正面防守提示。候选：[Adventure/MineCues.cs](Adventure/MineCues.cs)，SHA256 `ee57e731f80656eee4bf160d1f13ccd8dc8fc33a7001eb3360142db213c736ba`。只写本目录与 `.agents/tmp/m4-play-mine-cues/`。正式工程、上游、旧试玩、玩家档、配置与时钟未改；未启动 Unity。

## 汇合组

从项目根调用 `python -B .agents/plans/m4/play-mine-cues/apply.py .agents/tmp/m4-play-world-join/Project/Assets/Scripts`，或 `install(scripts)` 传同一目录。本组未执行此汇合。安装器仅允许该新副本或本组 `run-*/Project/Assets/Scripts`；依赖需独立文件，拒绝链接、现有目标、旧 meta、重复安装。只新增 `Adventure/MineCues.cs`，不改公共文件。

同命名空间 `DnfPixel.Adventure`。由汇合组在 `CombatSliceView` 中持有一个 `new MineCues(root)`，每次绘制调用 `Draw(battle, stopped)`，切出调用 `Clear()`，销毁原 root 前 `Dispose()`。`ReplacesWarning(CombatEnemy enemy)` 恒为 `false`：原视图的 `mine_cart` 扫掠、`mine_ore` 锁点椭圆与 `mine_hammer` 落锤椭圆已符合 `ResolveCharge/ResolveArea`，本包不另画范围或读取事件队列。

- 正面铜盾朝 `Facing`，只在 `MineShieldRaised(e)` 成立时出现；背击时仍留在防守侧。停下或破势后换青色裂盾，表示当前可攻，不推断打断成因。
- `MineLinkActive` 时督工与运石手头顶显示铜链、闭锁；异轨、锤击后段或打断使连线消失，同一位置换青色「1」下箭头。普通组合房直接指向运石手；死亡即撤标。状态图示见[六个掩码的放大记录](../../../tmp/m4-play-mine-cues/run-ds51cspv/icons.png)，与最终六张内存纹理逐字节一致，非引擎截图。
- 全部复用 `CombatSliceView.Position`，Point、32 PPU。双盾贴近时保留后排位置，盾只沿防护方向错开，裂盾向上错开。无独立计时、事件消费或战斗推进；暂停重复绘制同一快照，暂停中重试也可正确重画。切房、失败、清房、空快照均清除旧状态。

## 验证

从项目根执行 `python -B .agents/plans/m4/play-mine-cues/verify.py`。本次[输入摘要](../../../tmp/m4-play-mine-cues/run-xm1e_o91/inputs.sha256)、[编译产物](../../../tmp/m4-play-mine-cues/run-xm1e_o91/View.dll)（本机证据，重新运行生成新的 `run-*`）。安装试验拒绝硬链接、重复与错误路径，执行前后只读源 SHA256 一致。

1. Unity 2022.3.62f3 自带 Roslyn + 真实 UnityEngine Core、Animation、TextRendering 引用编译原 `CombatSliceView`、Combat、World 定义与候选。仅对缺省美术依赖 `HeroIdle`、`TrainingSprites` 提供最小声明。可用 `MINE_UNITY_DATA` 指定该版本的 Editor/Data。
2. pwsh `Add-Type` 执行 `m4-play-build` 真实规则和 `CombatConfig.json`，复用 `combat-c2/MineTests.cs`、`tapes.txt`；仅在私有副本将旧 `StartMineEncounter` 入口适配为 `StartEncounter`（04 主回放 A，另验 B），按入房、重试及每次 `Tick` 后、原断言取事件前插入观察。显示端替身记录像素、朝向、层级、显隐与释放，投影直接取原方法。原正面 X 格挡、背击、S 破盾、锁点躲避、后排拦截及三种断线、失败重试、胜利唯一全部通过。沿用上游单机制用例的坐标/决策延时夹具，五条完整回放未改初始数值。

| 回放 | 剩余 HP | 模拟时间 ms | 击败顺序 |
| --- | ---: | ---: | --- |
| 01 | 102/240 | 12700 | rail-1 |
| 02 | 98/275 | 17642 | ore-1 → rail-1 |
| 03 A | 112/335 | 15008 | ore-1 → rail-2 → rail-1 |
| 03 B | 151/335 | 14508 | ore-1 → rail-1 → rail-2 |
| 04 失败后重试 | 63/390 | 23267 | ore-1 → foreman-1 |

18,015 次画面检查；朝左/右/裂盾 2872/4444/2928 个，闭锁/优先 888/3201 个，4044 次清空，482 组重复暂停；双盾相交从 47 次修至 0（比较状态图标包围框，排除装饰链节），最多复用 22 个 renderer。另验跨房、冷暂停、重试与双次清除/释放。以上是规则回放和显示记录；仍待汇合组接线、Unity 实机核对与原标签/HUD 的遮挡、真人辨识与操作体验，不能据此判定 M4 退出。token 用量或压缩阈值不可读取，无法精确判断 90%。
