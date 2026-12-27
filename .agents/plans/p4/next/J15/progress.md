# J15 · 单人终局与南门交班

2026-12-26 上海，开发包完成。仅写 `next/J15/` 和 `.agents/tmp/p4-j15/`，根工程与候选未修改。基线 `p4-j07/built-input.sha256` 摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。

## 接入 J16

1. J07 副本先接 J09（`Campaign.Rumors`、`TrackRumor`），再复制本包 `Assets/` 三个新文件到同名路径，应用工程相对路径 `hooks.patch`。与 J09 已按此顺序实际应用。若副本位于其他 Git 仓库的子目录，需将父仓库排除在 Git 搜索范围外，见 `Checks/run.py`。只复制运行时代码，勿把 `Checks/` 编进游戏。
2. 四处旧文件：`Adventure/Campaign.cs` 接山门、显式确认、写锁和补打索引；`Adventure/M4Game.cs` 挂两项场景回调并优先处理交班菜单；`Adventure/CampaignHud.cs` 接入南门查看条件、战果确认和回镇页面；`Features/story/StoryHud.cs` 复用镇志图和卷末入口。其他包若也改 `Pending`，保留 `EndingRetry || EchoPending || First.RewardBlocked || route.PendingNode != null`。保留 `Confirm` 中的试炼胜利优先分支。
3. 再接 G05 `apply.py`，实现本包 `M4Game.partial void OpenEchoHunt()`。回响按钮先退出山门，再调用对方页面。单装本包没有回响实现，正式合流不可省略 G05。G05 同伴已反馈与本包、J09、G03、G04 联编成功；本包规则检查只验证到回响交接点。
4. 纯规则回放仍可直接 `Campaign.Confirm` 入场；实际场景挂 `ShowSummit`，先展示山门再调 `StartSoloTrial()`。各回放脚本若显式枚举运行时文件，至少要收 J09 的 `TownRumors.cs`。本包新 `Homecoming*.cs` 属界面层，只有在同时收 `M4Game` 或测试壳时才编入。

## 玩家可操作路径

- 南门选路右上角「山门 · 查看条件」随时逐项查看等级、守晷人实战、深庭首胜结算、交付星图和对应去向。四项均从 `CampaignTables.Rules` 与已提交进度读取，入场再由原 `TrialGate` 复核完整路线。符合条件的主线直接打开同一页，可挑战、追件、补遗、换装备预设；已通关另有重读。
- 保留六拍与基础招式限制。失败可从起拍重试；胜利只由确认保存首胜，撤回不能结算。写锁保留原 `PendingEndingId`，重试同一笔，成功才回镇、响首胜音与打开交班页。进度被其他会话改动时可明确放弃本次未保存的胜利并载入最新档。再战不发新凭据，不重写存档。
- 青棠交班复用 `StoryBook` 末页文字和原画。《留门》《灯下交班》《满座》由当前角色的真实传闻决定。选择「再战」「补遗」「换角色」或返回街上；补遗可追踪缺项、问居民、选中南门已有的首章补打。补齐后从镇志卷末「南门交班」重读，无需重复试炼。名册沿用原档案选择和场景重载。

## 验证与回退

`python .agents/plans/p4/next/J15/Checks/run.py` 退出 0。隔离目录 `.agents/tmp/p4-j15/check-tsy6d303/`，按 J07 实际编译响应文件引用和 C# 9 语言级别，离线 Roslyn 编译 J07 + J09 + J15 的 135 个运行时文件，产物 `DnfPixel.Campaign.dll` 摘要 `232fec9f635318cc9edb4be8135c07dbbd6acef20ed4010f27d10685cb0b201a`。

合成档和无界面菜单壳验证通过：四个条件逐个缺失且拦截；实际六阶段指令、失败重试、未确认不写盘；两次 `.writer` 互斥失败保留同一胜利；解锁后只多一个 `ending:ENDGAME_TRIAL`；持锁再战主档和备份原文不变；四个导航、后三章原址交互、重载后的三种尾页、名册切回原角色档案一致。首章救援仅注入合成的已领奖励，未重跑首章实战；场景和回响页以交接替身验证。未启动 Unity 或 Player，未验画面、听感、真人操作及正式合流；留到后期统一体验。

回退：按反序先撤依赖本包声明的 G05 接线，再逆用 `hooks.patch`、移除本包三份新脚本；也可从 J07 重建合流副本。不新增档案字段，不迁移或改动真实玩家档。token 用量或压缩阈值不可读取，无法精确判断 90%。
