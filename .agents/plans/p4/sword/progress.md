# 剑技道场 · 2026-12-26

交付：`Runtime/SwordPage.cs`（M4Game 分部）、`Runtime/SwordYard.cs`（隔离规则）、`Resources/P4/sword`。还需合并同级 `slash/Resources/P4/slash/skills.png`。按 2048 上限、Point、无压缩、无 mipmap、保持 NPOT 原尺寸导入。参见 [山道与剑光离线试摆](stage-preview.png)。

主级进入该页时每帧调用 `TickSword(float dt)`（秒），保持 `SyncSound()` 正常运行以播放 Hit、PracticePass；在 900×450 组内 `DrawSword(Rect area)`。返回由主级处理，离页冻结。输入遵循现有键位，默认左右行走，X 固定拂灯，A/S/D/F/G/H 六槽出招。右栏先点招式，再按槽位键或点槽位，已装备则互换。R 重练保留搭配。战斗、配招与徽章仅存于该实例，未改战役数值、玩家档和正式配置。

本轮自主定稿拂灯、穿林、挑星、燕落、归铃、远岫、叩山、绣结、松风、满庭月；承接 12 月 25 日 `batch-common/timeline.json` 中挑起、突进连刺、脱手波、交叉斩的起手与总持时，重做资源、浮空和衔接规则。`pack.py` 从项目自有 H11、outfit-motion-v01 双换、E1 和 S1 原稿取帧。动作共用横斩、追斩与破势骨架，剪辑随招式变化；剑光分十种，独立图集。

验证：仓库根执行 `python -B .agents/plans/p4/sword/check.py`。Unity Mono csc 联编冻结 B 的 75 个脚本与本页通过，仅 B 原有字段未用/未赋值提示。十招命中数、配招去重、剑意、空中追击、取消、脱手、挥空、冷却、离身转向、连击过期通过。默认 S → F → D → A → H → X 依次间隔 175、345、410、425、800ms，测得 12 击、827 伤害。`pack.py` 与 slash 图集联合离线试摆已目检。未启动 Unity、Player，最终 UI 和听感待主级集成验收。

token 用量或压缩阈值不可读取，无法精确判断 90%。
