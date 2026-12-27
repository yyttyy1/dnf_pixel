# J21 · 首章召唤师战斗包 · 2026-12-26 上海

**可交 J23 候选合流。** J16 战役 + 本包 + G08 实际 `SummonGear.cs` 已通过 Win64 托管引用的 158 个 C# 文件联编和 91 项离线断言。只开首章测试席；J20/G50 选角、三路营救及结算、完整战役和实机显示还需各自验收。根工程与 J16 原件未改。

## J23 接线

1. 从 G50 候选新建 `.agents/tmp/` 下的私有副本，按 J20 说明合入补丁和 Assets。以工程目录为参数运行 `python -B .agents/plans/p4/next/J21/apply.py <私有工程目录>`，再执行 G08 的接线。J21 脚本检查各处原始锚点后才写入；共改 8 个既有文件，新增 5 个脚本，复制 [P03](../../prep/P03/progress.md) 三张伙伴图并按原伙伴导入设置生成独立 meta。不要再覆盖整份 J16 文件；勿重复运行。回退用合流前副本。
2. 按 [J38](../J38/progress.md) 复制候选图集至 `Assets/Resources/P4/J38/`，使用 Point、无压缩、无 mipmap、保持 NPOT 原尺寸。这里只在召唤师战斗显示分支读取，未定稿的走、跑仍待审；资源缺失时回落到现有 `P4/mageart`。站、走、跑、转向取独立方向稿；手击、施法、受击、机动仍用原试炼动作。桥接为战斗节奏缩短，脚步、换姿衔接、战场遮挡及换武器视觉仍需 J23/J46 联调。
3. **入口只挂一次**：在 `Progression/ChapterSession.cs` 的 `AdventureSession.EnterChapter`，`chapterRooms.Start(battle, nodeId)` 成功且核实 `IsCurrent` 后、首个逻辑拍之前，按 G08 和 J20 的职业快照调用 `if (progression.Profile.classId == "summoner") SummonGear.Attach(battle);`。要求 `build.HasUnlockedSkill("summoner_basic")`；使用 G08 的入场构筑，不把剑士技能塞给召唤师。后续 `RetryRoom` 自动重建契约及装备账本。调用方若用新对象入新房则重新按职业挂载。未接入这一步时默认全是剑士，避免抢先开放。二至四章、终局和联机未开放，不要据此启用。
4. `CampaignControls` 已处理改键、按下、持续、零拍缓存和敲钟仲裁；程序化回放可直接构造 `CombatCommand`。`SummonControls.Read` 将同一帧第一个 tick 的按下沿与后续 tick 的 `held` 位分开。手击及续约长按先提交按下沿同时带 `SummonHold.Attack/Fox/Owl/Stone`，第 2–36 拍只带 `held`。暂停取消蓄按，失焦解除契约、共鸣、护阵和精拦增益，保留已付成本与冷却；死亡、清房、重试清理伙伴。原冒险册试炼独立运行。

## 战斗约定

- `A` 火狐首召 32，点追令 20 MP / 4 秒；`S` 铃鸮首次截令含立契，单扣 25 MP / 8 秒，优先打断前方可截目标；`D` 矿甲犰 22 MP，驻场减伤 8，点冲撞 2 秒。13 秒契约末 3 秒允许长按 36 拍续约，分别 32/28/22 MP；冷却不重置。仅显式命令结算伤害，伙伴无周期攻击，不能敲钟、代触救援或伪造撞墙。
- `X` 手击命中回 8 MP、12 共鸣。发令命中加 20 共鸣。满 100 且有伙伴时长按 0.3 秒合击，每只基准 45，松键不再手击。`Z` 护阵 108 拍、前 18 拍迎面精拦，成功回蓝一次；钟楼提示可执行时敲钟独占该次按下。`C` 跳跃、`Q` 借风印、`E` 星隙移，瞬移沿用 26 拍、384 拍冷却及 7 拍穿越窗口。键位均跟随改绑。
- `SummonSignal` 暴露 [SummonEvent](Assets/Campaign/Runtime/Combat/SummonPact.cs)。装备回调使用 G08 `SummonGear.Attach`，每房/重试有新 `RunId`，手令用 `CommandSequence`，伙伴命中用实例和 `AttackSequence`，合击只记一笔。冷却先乘构筑比例再返还；完美护阵强化下一次亲发截令；手击多目标回蓝一次。`Hit` 保留伙伴来源，`EnemyDied` 仍只投递一次给主人，兼容首领赏金。

## 复验

根目录运行 `python -X utf8 -B .agents/plans/p4/next/J21/verify.py`。脚本复用 P07 的编译工具，仅离线读取 J16 构建引用；在私有临时目录重新组装、编译、读 J38 的 15 段槽表及 P03 的 72 格，并直接读 `Assets/Data/Campaign.json` 构造合成战斗。无需玩家档、Unity 或 Player。

- 联编现场 `.agents/tmp/p4-j21/verify-9u9n5lik/`；[19 项增量](Checks/assembled.sha256) 摘要 `0a2825da69584f99be51083a84476b8dca1bfebfe3a5db2670dd9de970d6c904`，针对 J16 基线 `f58242db…c4d60`。G08 `SummonGear.cs` 摘要 `a9d04537a8669aa81ba72390b3e50e0ddb5c58ff4cdad89fdc4ad8a19ef2ba88`。
- 回放现场 `.agents/tmp/p4-j21/probe-02_24h2w/`；[输入](Checks/inputs.sha256) 摘要 `05082510a2d5ebd5d6bac5b1deb42aca341cc1dc551f7a11e6730013e443c78f`，见 [日志](Checks/results.txt)、[规则夹具](Checks/SummonerChecks.cs) 和 [装备及交互夹具](Checks/Integration.cs)。含剑士回归、无输入三宠过期、缺蓝、35/36 拍分界、护阵实落第 1/18/19/108/109 拍、改键后钟楼优先、手击多目标、精拦后截令、重复事件、三宠合击、单次击杀与清房。旧试炼单召狐空转 3 秒造成 81 伤害仅作对照。

未启动 Unity/Player、操作玩家档或提交。token 用量与压缩阈值不可读取，无法精确判断 90%；共享记录由龙维护。
