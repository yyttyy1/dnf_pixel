# 剑士动作校正 · 2026-12-28 上海

只读父本 `.agents/tmp/p4-battlebuild/run-battle01/Project/`，改稿在 `overlay/Assets/Campaign/Runtime/Features/`。不改玩法状态、时钟、镜头、战斗缩放、存档或旧成品。已交 PolishJoin。

- `hero/HeroMobilityArt.cs`：旧 `take-ka1ocnur` 的 #44、#348 都是 Crossing=2、CrossingTick=27、Action=None，首两次折霞完成时会启动 LinkRemaining。静止且可续接时沿用本段末帧 7 / 15；移动、腾空、受伤、死亡、离开战斗、其他动作与续接超时交还常规选帧。SHA-256 `0c78920ae0502ae4d205507d146efa85814d1ccd7a499aab8db70f40f52d7890`。
- `j50/LayeredHeroSprites.cs`：追斩改为后脚蓄力、大步上挑；破势后坐、抬脚、重踏压剑，减小一渡、三渡的前探。手、剑与刀光共用图集手心转轴，朝左镜像；低位袖口与手柄同移；按最长剑修正破势收招离地。`SilhouettePart(int)` 只暴露当前激活的非特效部件给遮挡层。SHA-256 `7aae55e438ecbcbb22a60a173abe9cd3239c7c1998ae2c5066601487431ccf0c`。

离线核验 `python -B -X utf8 .agents/tmp/polish-motion/probe.py`：用项目同版 C# 编译器与 CoreModule 独立执行 BladePose，读取 P4/j51/battle 实像素。A 25、S 29、cut 24，共 78 姿态，身体网格三角无倒置；四把武器共 312 个单元按握点旋转后最低可见像素不低于脚底。该核验不包含实机抗锯齿或实际画面。重拍组另验两次开关刀光时 #44/#348 为 cut 15、bend=True、step 2、tick 27、action None，左右均过渡至 16；观察 A11–17、S9–12 与 S18–23 手袖脚步、刀光和持剑。

token 用量或压缩阈值不可读取，无法精确判断 90%。整体交接由主会话归档。
