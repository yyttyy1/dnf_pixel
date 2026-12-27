# 怪物图鉴 · 2026-12-26

主会话复制 [CodexBook.cs](Runtime/CodexBook.cs)、[CodexPage.cs](Runtime/CodexPage.cs) 到 `M4Game` 所在程序集；依赖 `monsters/Runtime` 的 `EnemyPose.SheetPath` 和 `BattleScenery.PathFor` 以及战场本来就要导入的 `Resources/P4`，本包无新增图集。父页在 900×450 的 `GUI.BeginGroup` 内调用 `DrawCodex(Rect area)`。不读键盘、不写档、不改战斗状态。

点选章节、敌人、首领阶段及招式，可暂停、逐帧、慢放；下方按出没房间查看奖励。页面演示逐格等时，实战预警另列秒数。四章 12 名敌人、29 个招式和分阶段变招条目，覆盖撞铃、泄压、潮印、逆时回刻。攻略依照 `boss1` 至 `boss4` 规则撰写。掉落来自 `firstClears`、配方及抽选表，经验来自章节账本；进度按 `worldFlags` 的 `clear:` 记录，`claimedRewards` 已有勘察经验但没有实际首胜时显示可补打。

验证：工程根运行 `python -B -X utf8 .agents/plans/p4/codex/verify.py`，用 Unity 2022.3.62f3 自带 Mono 和运行程序集联编冻结 B 与图鉴、上游两个依赖，读真实 CombatConfig 与模拟角色档，验证全部 16 个房间、勘察/首胜状态、12 名敌人、29 组招式、27 张动作图集和 9 张关卡背景。624 个演示帧位均非空。没有运行 Unity Editor 或 Player；中文排版、翻页点击及游戏内播放仍待主会话验证。

token 用量或压缩阈值不可读取，无法精确判断 90%。
