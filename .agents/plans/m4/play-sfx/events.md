# M4 游戏音效事件表 · 接线草案 v1

依据[版本计划 §6.5、§9.2](../../../../docs/版本详细计划书-v1.md)，核对 [19:42:55 六包版](../play-build-next/progress.md)及九站、四组战场提示候选。下文源码行号相对于只读 [Project/Assets/Scripts](../../../tmp/m4-play-build-next/Project/Assets/Scripts/)，简称 `S`；提示包另附链接。**现状为静态核对，拟用事件名、声部与用例均待实现。** 正式工程、旧包和用户档不参与接线。

## 1. 声音入口与优先级

`Adventure/M4Game.cs:35–50,81–93` 只挂一个 [CombatAudio](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Audio/CombatAudio.cs)，八个短音共用 `AudioSource.PlayOneShot`；现有 `Muted` 一次停全组，无法单独抢占低优先音。`CampaignControls.Frame` 经 `Campaign.Tick` 的 `Signal` 转战斗事件，试炼另行出队。当前 `CampaignHud.PauseMenu` 与 `controls.ToggleSound` 直接翻 `Muted`，不能作为第二份配置保留。

- **P0**：本表触发、结果守卫、去重、预警及静音。**P1**：可选的环境细分音色，仅在有可靠事件时补。以下 A–D 是同时发声时的优先级，不是研发排期。
- 遵循[共用设置接口](../play-settings/contract.md)：`ApplyMix(AudioMix mix)` 只取 `sfxGain`，只乘一次，界面、试听也走该轨。首次同步前无声；正增益变化影响在播声部。`system.mute`（默认 M，可改绑）与暂停页同走 `ToggleSfx()`，不改音乐。`sfxGain == 0`、失焦或设备不可用时立即停声、清队列并丢弃新请求；恢复只收新事件，不补播。音频初始化失败不得妨碍战役、存档或画面提示。
- **A 预警**：`EnemyWarning`（含练习首警）、`TrialPulseWarning`、`TrialOpen`。仅**实际放行**的 A 音通知 [BGM 短时让位](../play-bgm/scenes.md)；两轨有声、聚焦且未暂停时生效，重复只延长让位，不改设置值。切场、暂停、失焦、静音、设备丢失撤销。BGM 不再消费战斗队列。
- **B 关键结果**：胜败、精挡、破招成败、阶段/印记、事务成功/失败；**C 战斗接触**：受击、普通格挡、命中、敌盾；**D 动作与导航**：挥砍、打开、取消、试听。建议首轮给 A 独立 2 声部，B/C/D 共 4 声部；满时先淘汰低级同类最早尾声，低级不抢高级，不排队延后。不同施法者的交叠警告保留，超过 A 上限保留最先落地的两种威胁；同刻同攻击可合为一声。胜败只在该回合结束后发，结束时清旧战斗尾声。暂停清战斗瞬时音，保留菜单反馈；继续不重发仍在画面的提示。
- **按固定步收集**：`Combat/CombatActor.cs:90` 为 120 Hz，`CampaignControls.cs:49–56` 一帧可推进多步。每步按原顺序读完事件再去重，不能按渲染帧、文字、按键或 `Draw/OnGUI` 触发。`CombatEvent` 无序号；在表现端给每次进入/实际重试分配新局号，每步记录步序、来源、目标、类型、`Detail` 和步内顺序；同一动作的接触在同一步合并，保留不同步的真实多段。出房清局，原对象重试也换局；暂停、静音和设备恢复不换局。结果以局号或成功请求号去重，写失败不占成功名额。

## 2. 八个现有短音与战斗缺口

现有映射见 [M4Game.PlaySound](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Adventure/M4Game.cs)。下表 `Btl` 为 [Combat/BattleSimulation.cs](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Combat/BattleSimulation.cs)。括号内为基线时长，末列为候选处理。

| 现有短音 / 方法 | 真实触发点 | 拟处理、优先级与去重 |
|---|---|---|
| `swing` / `Swing`（150 ms） | `Btl:450–451` 普攻起手同时发 `ActionStarted(BasicAttack)` 与 `Swing`；连按衔接 `:413–418` 只有 `ActionStarted(basic)` | D，首击只收 `Swing`；衔接补 `basic`。追斩、破势、已装攻击技可复用挥砍，按实际 `ActionStarted` 一次；防守、未施放、冷却或缺蓝不响。挥空只响挥砍。 |
| `hit` / `Hit`（240 ms） | `Btl:501–556` 一次有效判定遍历全部敌人后发 `Hit`，目标可为空；现把所有 `Blocked` 也送进来 | C，仅 `Hit`。同一步同招多目标合一，不从 `EnemyDied` 加一声；真实不同步旋风双扫、剑气多段分别计。玩家破招已响则吞同击 `Hit(Break)`；仅 `Hit(Break)`（如击杀或深庭裸核心）仍是命中，不推断打断。 |
| `warning` / `WarningCue`（220 ms） | `Btl:603–609` 及各章独立 `EnemyWarning`，`Detail` 为攻击 ID | A，按局、来源、起警步、攻击 ID 一次；`EnemyAttack` 是出招，不再起警。章节差异见 §3。 |
| `perfect` / `PerfectCheer`（360 ms） | `Btl:645–653` `PerfectBlocked`，玩家正面精挡成功 | B，按实际防守结果一次，压同一次普通格挡；开守、获得反击资格或按反击键不再播。 |
| `interrupt` / `Interrupt`（420 ms） | 旧映射把所有 `Interrupted`、`WallStunned` 混用。`Btl:534`、`CourtEncounter.cs:135` 玩家打断；`Btl:224` 敲钟；`:671` **玩家施法被断**；`:608` 撞墙 | B，仅 `SourceId=player` 且目标为敌时作主动破招；多敌同招合一。`world.bell` 用机关变体，按有效敲钟一次。`TargetId=player` 不播成功，随同次 `PlayerHurt`。撞墙走独立环境反馈，救援另验提交。 |
| `hurt` / `Hurt`（260 ms） | `Btl:641–679` 真实承伤才发 `PlayerHurt` | C，合并同击被断、扣蓝，致死由败北收尾；格挡、躲开、无敌帧不播。 |
| `clear` / `ClearRoom`（720 ms） | `Btl:690–694` `RoomCleared`，旧映射直接播放；`:253` 旧过渡 `Victory` 未映射 | B，去掉直接映射，按 §4 的确认结果每局一次。不能以末敌死亡、过渡 `Victory` 或胜利画面二次触发。 |
| `fail` / `Defeat`（720 ms） | `Btl:682–688` `Defeated` | B，真实战败一局一次；重绘、暂停退出、放弃、事务失败、练习未达成都不是战败。 |

**新增 P0**：`Guard`（C）仅 `Btl:658` 的 `Blocked` 且 `SourceId=player`，需与命中、精挡可听辨；敌方拦截用 `EnemyGuard`（C）。`BreakFailed`（B）仅 `Btl:545–552` 的同名事件（`Detail=armored`），每次失败判定一次；不从按键、没打中、没蓝、冷却、`Staggered`、退款或未见 `Interrupted` 反推。混合目标按实际事件，成功打断和破招失败不得由同次判定重复派生。

## 3. 四章与练习

对照 [CombatConfig.json](../../../tmp/m4-play-build-next/Project/Assets/Data/CombatConfig.json) 的 18 个 `enemyAttacks`。`ReplacesWarning` 只决定画哪种预警，不能屏蔽音频，也不能让新旧视图各播一次。`EnteredPhase`（`Btl:592`）仅表示首领切阶段，可加 B 级阶段提示，每敌每阶段一次，不能代替破招。

| 依据 | 起警与其他结果 |
|---|---|
| C1 `Combat/EnemyBrain.cs:22,139,193` | `watcher_charge / thrower_stone / gate_charge / gate_slam / gate_wall_charge`。敲钟以 `RingBell` 实际发出的 `Interrupted(world.bell)` 为准；空按、重复按无反馈。`WallStunned(gate_wall_charge)` 与敲钟、修钟分别记。 |
| C2 [矿区](../play-mine-cues/Adventure/MineCues.cs)，`Combat/MineEncounter.cs:40–48,89` | `mine_cart / mine_ore / mine_hammer`。`Blocked` 的 `mine.guard` 是盾手正面拦截，`mine.link` 是督工保护后排，均非玩家防守；同击多盾合一，若另有真实 `Hit` 可保留命中。盾裂、断线、后排箭头不是破招事件。 |
| C3 [裂谷](../play-rift-cues/RiftCues.cs)，`Combat/RiftBattle.cs:90–105` | `rift_ebb / rift_flood / rift_reflux` 水环，`rift_hammer` 直线，`rift_flash` 不可破青闪；区分快闪与长环提示。干岸只免水环，起警仍播。`MpDrained.Damage > 0` 才可给同次受击加扣蓝色彩，不得把零扣蓝或普通格挡算成汲能。 |
| C4 [深庭](../play-court-cues/Adventure/CourtCues.cs)，`Combat/CourtEncounter.cs:88–135,206–241` | `court_glint / court_script / court_arc / court_drain / court_seal`。两种墙 `script/seal`、弧斩可并发，按真实施法者放行；倒影不加第二次起警。正面真镜挡普通攻击、斩影、拆墙无独立事件，`court_drain` 直接改 MP，无 `MpDrained`；P1 如需细分须另给只读结果，不能凭消失或蓝条变动猜。 |
| [舟册练习](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Adventure/Campaign.cs) `:317–328,340–419` | `TideDrill.Tick` 已转发实战事件。反击练习构造时手置 `Warning`，第 150 步手置 `Attacking`，缺 `EnemyWarning`；`StartDrill(true)` 成功后补一条 A 级 `EnemyWarning(thrower_stone)`，不在第 150 步重播。旋风无来袭；两次真实 `Hit` 可分辨。第 300 步 `Done` 上升沿读 `Passed`，只发一次轻量 `PracticePass / PracticeMiss`（B），不发胜败、交付或奖励。提前离开只取消；重练重置局号。 |

## 4. 结算与重试：以提交结果放行

只在已有调用者旁观察一次返回值与本次请求的结果，绝不另做结算、重放输入或抢先出队。成功音替代同一次点击的通用确认音。`Pending` 消失、`Cleared`、显示文案、档案重载均不能单独证明成功。

| 路径 | 放行点与陷阱 |
|---|---|
| C1 [ChapterSession.cs](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Progression/ChapterSession.cs) `:83–129`、`AdventureSession.cs:178–186` | `SettleChapterEvent` 在 `OnCombat` 返回后才将 `RoomCleared` 或首次救援的 `WallStunned` 放回 `First` 队列。`Ok` 且本次 `clear:<node>` 生效，或已通关回访明确 `AlreadyClaimed` 且已有该实战旗标，才给本局 `ClearRoom`；回访无首胜/交付声。`GateReached` 也可能表示房间不符。失败 `RetryReward` 成功后可能冻结，不再经过 `Campaign.Tick:180`；建议 `Confirm:129–134` 共用原 `First.TryDrainEvent` 转发方法立即排空一次，不能只等下一个 Tick。 |
| 旧塔救援 `ChapterClaims.cs:166–206` | `C1-04` 首次 `WallStunned(gate_wall_charge)` 且提交后 `c1_h01_lamplighter` 由无到有才发 `Rescue`（B），覆盖该次撞墙音。此前已救则仅物理撞墙；写失败不播救援，重试成功只响一次。若与清房同批，两笔结果分开验，救援不能代替清房。 |
| C2–4 [ChapterRoute.cs](../../../tmp/m4-play-build-next/Project/Assets/Scripts/World/ChapterRoute.cs) `:106–184`、`Progression/RegionalClaims.cs:81–123` | `Tick` 在 `Dispatch` 后无论成功、失败或房间失效都可 `observe(RoomCleared)`。禁直接播。`RetrySettlement()` 同为首次和重试出口，须在它真正返回 `true` 的分支按原 `step.Action` 和提交前保留的 `ChapterIntent.RequestId` 通知一次；`Fight` 复核 `clear:<node>` 新增才播胜利。`SaveFailed / InventoryFull` 保留原请求，重试无第二条原始清房事件。`Current` 可能已改为交付，不能事后用它认定本次动作。 |
| 试炼 `Campaign.cs:140–148`、[TrialEnding.cs](../../../tmp/m4-play-build-next/Project/Assets/Scripts/SoloTrial/TrialEnding.cs) `:15–47` | `Victory:ENDGAME_TRIAL` 只登记本局击破。首胜在 `Leave` 保存，`TryRecordEnding(PendingEndingId)` 成功且 `CompletionFlag` 新增，才响一次胜利；回镇切场清旧尾声后再派发该确认音。写失败留原票等重试，`Campaign.Pending` 不含此票。入场前已 `Ended` 的再战无需写结局，可在本局真实 `Victory` 播一次通关，不播首次存档/奖励，离开不重播。 |

## 5. 单人试炼的专用队列

`Campaign.cs:104–107,166,176,188` 进入、重试及每步调 `DrainTrial`，当前只留最后一条 `LastSignal`。在**原循环内**逐条转发 `TrialGate.TryDrain` 的成功返回值，保留 `ObserveEnding`。不可另起消费者或只看 `LastSignal`。按 [SoloTrial.cs:139–198](../../../tmp/m4-play-build-next/Project/Assets/Scripts/SoloTrial/SoloTrial.cs) 的 `Elapsed:类别:其余字段` 解析；同一步可能既开窗又得印、换阶段。键取局号、`Elapsed`、类别及完整后缀；印记所属阶段取当前 `Cue` 游标，下一条 `Cue` 才更新游标，避免用已跳转的 `Step` 倒推。

| 实际信号或边沿 | 拟反馈 |
|---|---|
| `Cue:<名称>` / `Open:<名称>` | `TrialStage`（B）/ `TrialOpen`（A）各一次。依 `CampaignTables.cs:105–111` 起拍、错拍、倒流、折线、返照、留痕，局部开窗步分别 180、102、1、90、90、60；倒流相隔一步，开窗优先、阶段音缩尾。 |
| `Beat:1/2:<动作>`、`Fold:1/2:<动作>`（1 或 2） | B，首印一次，`Fold:1` 合并目标换位；第二印与下一阶段 `Cue` 同步时合为一次阶段收束。按事件确认印记，不依赖读到 `Marks==2`。 |
| 倒流脉冲前，**没有**字符串预告 | 复用[只读信号](../play-trial-cues/TrialCueSignals.cs)和[画面条件](../play-trial-cues/TrialCues.cs)：每个实际步后在 `Fighting` 且 `Drain`、`0 < NextPulseIn <= TicksLeft`、`NextPulseIn × TickMs <= 500 ms` 首次满足时发 A 级 `TrialPulseWarning`。按局、阶段、`LocalTick + NextPulseIn` 去重。脉冲步为 180/360/540/720，提前打断立即撤警；超时 840 前无第五次。 |
| `Evade / Block / PerfectBlock / Hurt` | [TrialPlayer.Pulse](../../../tmp/m4-play-build-next/Project/Assets/Scripts/SoloTrial/TrialPlayer.cs) 每次实际脉冲返回其一。脉冲落点与闪避、普通格挡、精挡或受击合并成一声，不另叠通用打击。致死 `Hurt` 紧随 `Failed:Defeated` 时败北优先。 |
| `Interrupt`、`Failed:Expired:<机制>`、`Failed:Defeated`、`Victory:ENDGAME_TRIAL` | 倒流破势成功一次，与同步 `Cue:折线` 合为一次破招转场；当步不补脉冲。超时与击倒各按真实失败发一次败北，胜利按 §4。重试从新局 `0:Cue:起拍` 开始。 |
| 未暴露的试炼攻击 | `TrialPlayer.Cast` 成功、倒流非破势命中、核心普通命中没有对应战斗事件；如需完整挥砍/命中，后续仅从 `Cast` 确实起手、`Hit` 返回真处补只读通知，压掉同击印记/打断/胜利的重复命中。试炼无 `BreakFailed`，不臆造失败；F/G/H 维持关闭。 |

## 6. 九站、工坊与界面

[CampaignTown.cs.in:78–162,182–225](../play-town-actions/CampaignTown.cs.in) 的 `OpenSite / PickSiteRow / CloseSite` 复用原 `Campaign` 回调。只在最终操作归属处发一条意图结果：成功打开或切入为 `UiConfirm`（D，中性），主动返回为 `UiCancel`（D）；事务动作只发本次提交成功音或 `UiError`（B，失败提示）。按键和鼠标同路，单次操作仅一次；无效点击、悬停、同页重复选择、读取状态、重绘、`Refresh/EndSite` 自动收尾不响。一个写请求可重试多次，失败每次主动尝试至多一响，成功每请求只响一次。

| 站点 / 入口 | 触发与排除 |
|---|---|
| `gate`、`notice_board` | 进房以实际进入为准。手记、翻页、查看任务不领奖。`Campaign.cs:225–229` 首章 `ClaimChapter(...).Ok` 才播 `Delivery`，勘察多项回填同一请求一次。区域 `OnInteraction` 走 §4 的统一出口，`Deliver` 提交后播交付，`Choose / Resolve` 按新选路/调查提交播完成；`Enter` 本身不算提交。 |
| `bridge`、`clock`、`inn` | `Campaign.cs:247–260` 和 `CampaignTown.cs.in:150–156` 当前只取 `.Message`，需保留 `Repair / RestAtInn` 的 `WorldResult`；`WorldService.cs:152–219` 仅 `Ok` 播 `RepairBridge / RepairClock / Rest`。预览、默认取消、已修查看、封锁、缺料均无成功音。修钟不等于战斗敲钟。 |
| `cracked_wall` | 裂墙可显示 `successText`，仍只是线索。进塔、普通胜利、重读灯景无救援声；只认 §4 救援。 |
| `storage`、`dojo` | `CampaignHud.cs:105–132,368–446` 和 `Campaign.SetSkill`：装备、卸下、切预设以服务 `Ok` 且结果变化为准；技能以 `SetSkill` 返回真且槽变化为准。比较、换候选、选槽、手记不作提交；练习进出见 §3。 |
| `workshop` | [CampaignHud.cs:670–803](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Adventure/CampaignHud.cs) 真实入口 `CraftGuide → CraftReview`，不用旧 `Workshop` 隐藏分支。只在 `Craft / Ascend` 返回 `Ok` 且 `Code=Ok` 后、`CraftOpen` 重置前按 `craft.Request` 播 `Crafted / Ascended`。升阶认 `target.instanceId`，不以同名或展示编号去重。挑配方、查来源、选实例、取消和目标失效不算完成；失败保留原目标和请求。 |
| 保存、暂停、设置 | 快存/保存退出只认 `SaveNow` 返回真，退出不为播音延迟。`UiPreview` 仅明确点击试听时发一次，退出试听清尾；预览、滑动、恢复默认、配置载入、`ApplyMix` 均不触发业务成功。取消或失败先恢复 mix，再按有效增益给取消或错误；保存成功才可响保存。改键 `InputRouter.cs:49–71` 的 `Assign.Changed`、`Changed` 回调即使写失败也可能出现，须有实际保存回执才能报已保存。 |

## 7. 后续验收用例（本轮未执行）

在新的隔离副本以记录器代替播放端，区分原始信号、去重后放行、抑制原因、BGM 让位；记录局号、步序、请求及结果，不记录档案内容。仅用测试档模拟写失败。下表计数默认有设备、未静音。每组反例都要求**对应成功音为零**，重试成功才计一次；自动回放另核实规则事件、奖励、时钟和档案结果与无音效时一致。

| 编号 | 操作 → 预期 |
|---|---|
| T01 | 普攻挥空、连按衔接、追斩、多敌、多段 → 每次实际起手一次，挥空零命中，多敌单击一次，旋风双扫两次。玩家挡/精挡/敌盾/背击受伤/施法被断分别核对；被断零主动破招。 |
| T02 | C2 双盾与连线、C3 双环及两岸、青闪破势失败与长环打断、C4 倒影与墙弧重叠 → 各真实预警至多一次，重绘无增量；青闪失败一次、长环成功一次、挥空零失败，干岸零水环受击。 |
| T03 | 练习两种各达成、未达成、提前离开、再练；实战战败后重试 → 反击局首警一次，提前走无结果，完成一次练习反馈且不发奖，真实败北一局一次。 |
| T04 | C1 清房、旧塔撞墙分别阻塞写入，重复确认再解锁 → 阻塞时无通关/救援，清房成功无需再走战斗步就响；救援一次，重读、看灯、普通回访不重发。敲钟仅合法窗口一次。 |
| T05 | C2–4 清房或交付模拟写失败，另测清房背包满和过期路线 → 原始 `RoomCleared` 不放行，原请求成功重试只播相应清房或交付，过期请求始终无成功。首章公告回填多笔只一响。 |
| T06 | 桥钟分别从山门和站点进入，默认取消、方向和确认同帧、返回、缺料、锁写、重试；旅店取消/阻塞/重试 → 只给成功事务一声，另一地标与再次查看无修复声。 |
| T07 | 制作与同名装备升阶分别查看、取消、换目标、阻塞、重试或失败后取消；再测重复请求、旧实例、背包满及切预设/技能写失败 → 取消无完成，未提交不扣料，只有真实成功的请求响一次。 |
| T08 | 试炼双向完成，另跑各阶段超时、脉冲击倒、重试 → 每局完整通过六次切入和六次开窗；倒流拖至超时且存活时四次预警，无第五次；换位、暂停重绘、末步打断无重复或虚报。首胜锁写、重试、旧票、再战 → 首次只在保存成功后响，再战无首次结局音。 |
| T09 | 键鼠分别跑镇内设置、改绑 M、暂停、试听、取消、保存失败、重试、回镇重启；失焦、断开/恢复设备 → 试听一次，取消及失败无保存音，增益还原；音效零时无声、无让位、恢复无补播。改键仅本局生效时无保存成功音。 |
| T10 | 有声设备上听密集连击叠两名敌人起警、精挡/普通挡、青闪与长环、结算重试与回镇；确认预警清楚、无爆音或重复尾音。无声启动及总静音另跑同路线，凭画面可完成。真人听感独立记录。 |
