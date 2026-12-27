# P13 · 抹平者六段远征 · J27 预制 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`；仅写此包和 `.agents/tmp/p4-prep-p13/`。**J23 + Trial 与 J25 锁版均通过 24 路模拟按键和 239 项断言，144 行阶段记录一致。** 尚未进入 J26/J27 正式工程。交付 [13 项清单](evidence.sha256) SHA-256 `2044bfdcdda90f60c04023111f03052dbd9c50a63f0d083fd6a925af25545c25`，已逐项读回。

## 同一房主规则

[EraserRaid](Runtime/EraserRaid.cs) 从 `CampaignTables.Rules/Cues` 取得 50 级山门的六段顺序、时间、目标、同步面板、脉冲伤害，交 `TrialRoom` 校验。每席运行一个 [RaidFighter](Runtime/RaidFighter.cs)：剑士复用 `TrialPlayer/SkillTimeline`，召唤复用 `SummonGrowth.Project`、`BattleSimulation`、`SummonGear`、`TrialCaster`。仅服务器计算命中和贡献，F/G/H 沿用试炼关闭；练习 `BellRaid` 只复用其时钟、站钟、救援和定线节奏。双席上限固定，不因掉线临时降成单人。

| 段 | 玩家操作与反制 |
| --- | --- |
| 起拍、错拍 | 看开窗，各收两次本人命中。剑士普攻或追斩，召唤点按手击。两席可补拍，伙伴无资格；提早挥空、背身、错线不给拍。末拍先判命中再判过期。 |
| 倒流 | 转段每席仅抽空一次 MP。每 180 拍一轮，落前 120 拍交替固定一席纵深；走出瞄准线、跳跃、回风守或护阵可防。打导体回蓝，25 蓝破势或截令中断；同拍双断只破一次、只扣一次核心血。 |
| 折线、返照 | 镜面位于 620/755、500±56。本人落地进钟 ±50/28，对钟心有效命中。单人按顺序跑两钟，双人各签一钟后同站 120 拍，再反向交换。离位保留印、清连续计时；倒地丢本人印。双人本段倒地一次性宽限 360 拍，容纳救援、回位与重新站稳。 |
| 留痕 | 每席 100 初始核心血，扣除倒流那一击。两边夹住核心并在 72 拍内各命中一次才延长 60 拍，最多 180。360 拍一轮，落前 144 拍定线；在预警内破势或截令取消本轮并延长 120 拍，最多 240。并发过量伤害按比例分摊，战报只记实际削血。 |

队友倒地，靠到 ±66/40，空闲时长按交互 120 拍，恢复 60 HP，保留已花 MP 与冷却；松键、脱离、受击或清键中断。近身救人优先于护阵。两席皆倒或单人倒地失败，`Retry()` 只接受失败局，重新建技能、契约、贡献和钟位；通关后输入不再推进。`Beats/Interrupts/Swaps/Saves/Blocks/Flanks/CoreDamage` 分席记录，不据伤害占比授奖。

## 接线与回退

1. **只在副本应用。** J25 / 继承其试炼的 J26：先 `git apply --check <本包>/TrialHooks.patch`，再 `git apply <本包>/TrialHooks.patch`。J23 则先贴 `next/J25/Trial/trial.patch`。钩子只涉及 `Assets/Campaign/Runtime/SoloTrial/{TrialPlayer,TrialCaster}.cs`，增加倒地恢复、读取破势冷却与核心预警可截令参数（旧调用默认关闭）。复制本包 `Runtime/*.cs` 到同一战役程序集的新目录；不要把 `Checks` 编入产品。正式接入由 J27/J30 统一处理 Unity 元数据与战役入口。
2. P17 入场、P16 从合法构筑同步后，P19 把**原始共享** `CombatConfig`、局种、`string[] jobs`（`swordsman` / `summoner`）、`CombatBuild[] builds` 交 `new EraserRaid(config, seed, jobs, builds)`。席 0 房主、1 客机。合成档仅用于验证，投影与资格外层负责。运行中禁止替换构筑；本包复制传入面板，拒绝未同步基础数值或缺本人关键招。
3. P14 房主按 120 Hz 调 `Step(new RaidPress(command0, heldZ0), new RaidPress(command1, heldZ1))`，单人省略第二参。使用当前改键后的 `CombatCommand` 短按和 `SummonHold`，交互按下沿给 `Ward`，持续态给 `InteractHeld`。失焦或重连清键时调用 `ClearSeat(i)` 并清外层键缓存；续局保留原房主实例，`Snapshot()` 为 [RaidFrame](Runtime/RaidFrame.cs) 展示副本，不支持从客机快照反推战斗。P18 消费该副本；P19 只从正式房主 `TrialState.Cleared` 触发 P15，出房释放对象，重开换局号。P13 本身无网络、档案、发奖或外层 UI。
4. 回退：撤销调用接线与本包新增脚本，再在未叠其他改动的接入副本逆贴 `git apply -R <本包>/TrialHooks.patch`；遇重叠从锁版重新组装。无需改档。

## 已验与边界

工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P13/Checks/run.py`；追加 `--j23` 用早期路径。脚本在独占临时目录新建子目录，按候选清单核源码和数据，只用 Git 补丁、.NET 8 Roslyn C# 9、现有 Unity 托管引用。`Checks/Keys.cs` 代替硬件采样器，其余保留 `InputRouter`、`SummonControls` 按下/持续/释放和原技能判定。测试合成基础面板，未访问真实档。`Checks/RaidPilot.cs` 仅供按键回放和 P19 联调。

| 输入 | 本地证据与结果 |
| --- | --- |
| J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` + Trial `429c37759547f673a76eacb74be8d193aac4de8751cfcade967c72101e974528` | `run-e9wo1wqf`，[172 源及数据](Evidence/J23-inputs.sha256) |
| J25 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d` | `run-e03_so36`，[173 源及数据](Evidence/J25-inputs.sha256) |

[实际输出](Evidence/results.txt) 与 [阶段 CSV](Evidence/runs.csv) 两路径均逐字节相同。剑、召、双剑、剑召、召剑、双召，种子 1/2 各镜像一次，每路分别读当拍和落后 20 拍、每 6 拍采样的状态，共 24 局。另验早/末/迟拍、960 拍核心收尾、末拍打断、定线离开、精挡回能一次、同拍双断、同侧无夹击、宠物与背身误判、同钟不计、跳离清站、双职 119/120 拍救援、断键、晚倒地复位、团灭重试、终局冻结与快照隔离。编译仅见原 `M4Game` 三条 CS0169。模拟旧快照非 TCP 实测。J26 仍须复核接口、正式网络、真实构筑和结算、HUD 与本机/双机可玩性；未启 Unity / Player、未真人试玩、未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本页交接。
