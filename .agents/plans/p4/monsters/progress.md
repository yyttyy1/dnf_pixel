# 四章战斗视图 · 2026-12-26

[四章同尺合成](lineup.png) · [原寸动态对照](lineup.webp) · [战斗视图](Replace/Adventure/CombatSliceView.cs) · [动作采样](Runtime/EnemyPose.cs) · [战场选择](Runtime/BattleScenery.cs)

12 个敌人、27 张图集（1,296 帧位，含持帧复用），覆盖 16 个主线房间。新视图沿用规则脚底和层序，撤掉占位倾斜、缩放和遮脸英文标签。各自跟随待机、移动、蓄力、出手、恢复、破势，首领保留二阶段和变招。首章抛石第 450 ms 由手持交飞石；守门人另有换相、敲铃、受创、撞墙/撞钟动作。技能恢复期保留上次锁定招式，重试按实际对象清除。同步接入剑士动画、首章五招特效、独立预警，不改变规则或档案。试摆并非实际房间刷怪，未画技能预警和 HUD。

**主工程接入**：以 `.agents/tmp/m4-sound-win64/Project/Assets` 为基准。用本包 `Replace/Adventure/CombatSliceView.cs` 替换同名脚本。复制 `monsters`、`hero`、`monsterfx` 的 `Runtime` 到同一程序集，合并这三组及 `beast1`–`beast4`、`mine`、`rift`、`court` 的 `Resources/P4/` 至 Unity `Resources/P4/`。Point、无压缩、无 mip、NPOT None、上限至少 2048。保留旧构造、`SetBackdrop` 和 `Draw`。`M4Game.cs` 仅需：

1. `Awake` 在 `view = new CombatSliceView(...)` 后加 `game.Signal += view.OnMonsterSignal;`（给格挡、受击特效，不消费事件队列）。
2. `DrawStage` 把旧 `view.SetBackdrop(...)` 换为 `view.SetCampaignBackdrop(game, battleMountain, battleTower);`，后面照旧 `view.Draw(...)`。此处统一分配 C2 矿坑、C3 裂隙、C4 审庭。

首章原包是灰底图，现用本项目 `.agents/art/production-v1/S1/preview/` 的 `battle_mountain{,_pair,_sentry}.png` 作为 `field/pair/sentry`，`S2/preview/{available,used}.png` 对应钟可用/已敲状态，字节直接复制。`EnemyPose.SheetPath(enemyId)` 可复用作图鉴首帧路径；上方首格为原姿，8 列 6 行，小怪 128²、首领 256×224，面左、底中向上 12 px、32 PPU。

**验证**：根目录 `python -B .agents/plans/p4/monsters/check.py`。仅在 `.agents/tmp/p4-monsters/` 给冻结版入口接上述两行，Unity 2022.3.62f3 Roslyn 联编 81 个源码及回放脚本通过，原有 3 个未用字段提示。Mono 399 次规则快照采样及暂停复绘、全部图集帧位 RGBA 与非空检查、16 个节点映射 11 张 1194×672 全不透明背景通过。`python -B .agents/plans/p4/monsters/lineup.py` 生成并目视核对同尺试摆。未启动编辑器或 Player，未合入其他组新增首领规则；实机遮挡、顿帧、贴图导入和手感待主会话联验。token 用量或压缩阈值不可读取，无法精确判断 90%。
