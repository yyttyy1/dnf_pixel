# C1-04 · 守门人「借声撞钟」

2026-12-26，`D:/dnf`。原创战斗逻辑与操作指示已交给主会话。只改本包与 `.agents/tmp/p4-boss1`，未改冻结输入、根工程或玩家档。动态稿由本组选择，待集成后的真人手感和声画验收。

## 玩家可以做什么

- 第一阶段按实际招式提示侧闪、近身破势、格挡；半血时出现悬铃。先上下走到金线，守门人起身后追踪玩家纵深 820 ms。其间能改变方向，也能把悬铃引到墙上。红线亮起后方向锁死，保留原冲锋的 720 ms 预警。
- 贴合铃线（脚底 ±24）后上下错开，冲锋撞铃使其倒地 2.1 秒、回蓝 25、追斩冷却归零。追斩仍需普攻命中起手。撞到边墙继续按原判定触发隐藏救援；撞到悬空铃不发撞墙凭据。破势和钟楼的一次性敲钟可正常截断冲锋。
- 撞空时，守门人锁定玩家横坐标，960 ms 后锤圈与纵向断阶震同时落下。横移出裂缝与锤圈、起跳到离地 8 px、正面格挡均可解；两种区域重叠只算一次。其后至少间隔两次原有招式再出现下一轮，无全屏秒杀或强制等待。
- 目标是让初学者读脚底线、掌握纵深与跳跃，熟练玩家可主动布置输出窗口。没有新增永久数值、强制锁血或存档字段。

## 接入

- `Runtime/GateBellFight.cs` / `DnfPixel.Combat.BattleSimulation`：主文件声明 `partial void ResetBoss1(); partial void StepBoss1(float ms);`，`BeginRoom()` 末调用 `ResetBoss1();`，`UpdateEnemies(float deltaMs)` 首行 `if (enemyAi) StepBoss1(deltaMs);`。本模块只在 `EncounterId == "C1-04"` 且有 `gatekeeper` 时激活。
- `Runtime/GateBellHud.cs` / `DnfPixel.Adventure.M4Game`：声明 `partial void ShowBoss1(BattleSimulation battle);`，在 `FightHud()` 尾部调用 `ShowBoss1(game.Battle);`。1280×720，提示条 y154–208，地标随战场脚底投影。可把 `CampaignSignals.ObserveAudio` 里 `world.gate_chime` 的 `Interrupted` 事件也路由至已有 `Bell`。
- 继续使用 `gate_wall_charge` 和 `gate_slam` 的动作、状态与原攻击判定；与 beast1/monsters 对过阶段。各分区判定和 UI 共用同一组位置及状态，UI 不推进计时。

## 已验证

1. 从根目录 `pwsh -NoProfile -File .agents/plans/p4/boss1/check.ps1`。实装本包的冻结 B 测试副本，Unity 2022.3.62f3 自带 Roslyn 编译全量运行脚本通过，只有 B 中 3 个旧字段未使用警告。120 Hz 实跑：两次相同指令均在 tick 591 结束撞铃，悬铃无假墙事件；侧墙实撞 tick 565，1 次铃与 1 次撞墙。敲钟中断无追震；原地吃震仅一次，跳跃和横移均零伤。重试不残留，旧训练房不启用。默认 `BattlePilot` 无专用打法可过关，剩 42 HP，13250 ms。
2. 再运行 `pwsh -NoProfile -File .agents/plans/p4/boss1/route-check.ps1`。沿用 M4 `sound-integration/replay.ps1` 的真实控制器与键盘替身，单独跑 `RescueProbe`。标准线、断桥、钟楼、首战救人、90 级晚回访全部通过；钟楼线仅敲钟一次，三条路线进入 C2-01，普通重打不重复发奖，结算写锁后重试只发一次、读档保留灯景，满级回访加 0 XP 后仍可进试炼。此验证是冻结 B 加本组，不替代其他组同版集成测试。

## 设计参考（只研究玩法）

- 2021《像素勇士传说》手动探索、走位引怪与首领房：[17173，2021-11-19](https://dnf.17173.com/content/11192021/090011775.shtml)。取其短回路：靠走位先解决眼前一招，再争取输出时间。
- [DFO 使徒奈波尔团本，2025-06-24](https://www.dfoneople.com/news/updates/4537/Nabel-Raid)：观察敌人的可反制预警并换取有利时机。这里转化为横向冲锋的纵深诱导。
- [DFO 狄瑞吉团本，2026-02-24](https://www.dfoneople.com/news/updates/4795/Delezie-Raid)：利用攻击窗口争取破防和冷却收益。这里限定为一招刷新、回蓝和短倒地，不直接复制机制、技能、角色或素材。

token 用量或压缩阈值不可读取，无法精确判断 90%；本包交由主会话汇总。
