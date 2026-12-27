# P04 · 回声铜矿战斗特效 · 2026-12-26 上海

独立美术包已定稿。先看[实景动作回放](motion.gif)和[十幅同刻试摆](proof.png)。交付 [RGBA 图集](Resources/P4/chapterfx/mine.png)、[帧时及事件表](Resources/P4/chapterfx/mine.json)、[原创绘制源码](source/mine.js)、[两路事件抽查](cases.csv)和[源文件与成品指纹](verification.json)。未改正式工程、技能、战斗逻辑、存档或其他包；只写本目录和 `.agents/tmp/p4-prep-p04/`，未提交。接入归 P07 和龙。

**交付坐标。** 与 P07 约定按本包 `Resources/P4/chapterfx/mine.png` + `mine.json` 取件；其 `prepare.py` 装配时将后者命名为 `mine-clips.json`，对应运行时键 `P4/chapterfx/mine`（Texture2D）和 `P4/chapterfx/mine-clips`（TextAsset）。2048×1728，256×192 每格，8 列，从左上逐行 0 起，末 4 格留空。32 PPU，Point、Clamp、无压缩、无 mip、NPOT 原尺寸、maxSize ≥ 2048。每帧左上锚 `(128,166)`，唯喷汽 `(128,184)`，Unity pivot 为 `(px/256,1-py/192)`。身体原帧朝左，特效向右；`Facing < 0` 时仅镜像特效，固定铜栓不镜像。建议排序 1：脚影 0、预警填充 2、角色与判定边线 1900、矿道标记 1950/1951、IMGUI 均在对应层。图中未把箭头、叉纹、锁、盾牌、脚标或文字烘进图集。

|敌人与事件（Type / Detail）|剪辑 / 帧号|帧率 / 最长时长|锚点和触发限制|
|---|---|---|---|
|`mine_shield` · EnemyAttack / `mine_cart`|cart · 0–11|24 / 500 ms|source 随车脚点。车轮抛火星，铲盾前留短风痕。双盾按实例 ID 分开，出攻击态即停。|
|`mine_slinger` · EnemyAttack / `mine_ore`|tip · 12–17|30 / 200 ms|source 跟随卷扬斗，矿粉沿空斗卸下。与下条同一事件。|
|同上|ore · 18–27|25 / 400 ms|target 锁定 `TargetX/Y`，`AttackResolved` 后才出碎矿。非追踪弹道，不猜玩家位置。|
|`mine_overseer` 两相 · EnemyAttack / `mine_hammer`|hammer · 28–35|25 / 320 ms|target 同上。锤面离脚约 97，锁点 134，画面重心按前方 −37 px 贴地。进入新预警或眩晕即截尾。|
|二相 · EnemyAttack / `mine_vent`|steam · 36–41|30 / 200 ms|source 双排汽口暖雾，六种应对共用。无反震色，进入眩晕即停。|
|首相 · WallStunned / `mine.pin`|pin · 42–53|25 / 480 ms|point `MinePinX=404`，`MinePinY=450/556`，不是事件中的督工坐标。正伤害且 `MineChainCut` 时两截栓头弹开。|
|二相 · WallStunned / `mine.recoil`|recoil · 54–67|25 / 560 ms|source 后阀回流，仅正伤害、`MineCounterExposure` 且督工仍存活眩晕。不能仅凭起跳、格挡、破势、切相、`MineHammerStopped` 或 `MineExposed` 推断。|

**时序。** 章节表预警/生效/后摇（ms）：横冲 880/500/1050，抛石 920/100/740，落锤 1020/150/1580。`MineEncounter.cs` 的泄压是独立招式 960/175/1110；二相完整落锤才能接泄压。EnemyAttack 表示进入生效，圆形结算在后一个有效 tick。片段从 `StateMs` 取帧，正常后摇加该招生效时长，切相、死亡、重试、中断和下一预警清除陈旧片段；铜栓或反震只读各自 WallStunned 的眩晕时间。`frameStartsMs` 是显示用毫秒，运行使用 `floor(ms*fps/1000)`，不累加四舍五入时长。

**画法与复验。** 仅参考 J16 `beast2` 姿态、矿场与 `hero/base`、J11 状态 / HUD、首章 monsterfx 接口。项目 pixelfx MIT 的两段参考仅在私有副本查看；七段均自行绘制，未复制示例配方、角色或第三方图像。三轮看图：按锚点起稿；喷汽改半透明分段扫线并降低开销；同刻试摆后把被贴身角色挡住的冷色亮点移到后阀，增加空斗矿屑。最终 pixelfx **7/7、零警告**；68 帧非空且全部不同，与离线独立逐片导出像素一致，四边至少留 2 px，单次动画终点透明。

在仓库根运行下列命令（Node、Python 3.10+、Pillow、PowerShell 7.4+、微软雅黑；需本机 J16 候选和 J11 Checks）。`bake.py` 只复制技能内核到隔离目录。`capture.py` 只读 `.agents/tmp/p4-j16/Project/` 后复制所需战斗源码和 Campaign.json，复用 J11 的命令输入与 HUD 记录器，仅给记录器加采样，使用内存合成角色。`verify.py` 复查并更新本包指纹。

```powershell
python -B .agents/plans/p4/prep/P04/source/bake.py
python -B .agents/plans/p4/prep/P04/source/capture.py
python -B .agents/plans/p4/prep/P04/source/proof.py
python -B .agents/plans/p4/prep/P04/source/verify.py
```

J11 场景 **56/56**，437 快照。22 个关键时点覆盖上下道岔、两种反震、换轨、普通挡、背身、灼伤、铜栓、截锤；另查双盾与卸斗并发、圆形未判定和接续预警。例：A 路 Jumped 1516 进入锤击尚无判定、1520 锤击、1536 预警接管、1651 喷汽、1652 起跳结果锁存、1673 反震、1696 冷色回流；同路 interrupt 1435 后无泄压或反震。离线静图按 P07 锚点与状态门槛复原章节 HUD、角色、预警；GIF 为 30 Hz 六段截取，片段间停 200 ms。图为战斗局部，省略通用上下栏、阴影、受击闪色与镜头抖动；未运行 Unity、Player 或 P07 联编，运行时完整遮挡和慢帧由合流后核验。

本文件兼独占区阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
