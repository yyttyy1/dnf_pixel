# 策划 4.0 · 本轮并行总单

**2026-12-28 上海 · 用户已暂停巡检，优先于下文及旧交接。** `DNF-AutoDispatch-3m`（实际间隔 20 分钟）已禁用且已停止运行中的实例，项目 `dispatch-3m.py` 的 `paused` 已置为 `true`。旧信号 `565d54965e` 留存，不再处理、回执、派巡检或执行 tick，不自动恢复。当前按用户要求直接核实游戏画面，判断是否达到成品水准。

**2026-12-28 上海 · `2c486d1d62`。** 原验收限流后，独立只读 `accept_battle_recover` 已核 [BattleLook](solo/BattleLook/DECISIONS.md) 三案、旧包和双职两树各 2,077 件及 21 项证据。双职已完成同版离线预检，未出包。剑士以 `p4-townbuild/run-town02/Project` 为只读父本，镜头不变，战斗剑士统一 0.68。`blade_ref` → `blade_pose`（BattleMotion），`battle_anchor`（BattleAnchor）承接影子光环。`battle_style` 三案审校、`battle_stats` 数据、`battle_notice` 警示、`battle_glyph` 图标各自独占 BattleLook 对应文件，`battle_hud` 负责 BattleHud 切换和接线。`battle_join` 独占 BattleJoin 离线合流，龙验清单后才交 `battle_pack` 独占 BattleBuild 及 Win64 构建，`battle_camera` 独占 BattleFilm 实拍与录像，验后再发新版。`twin_rebase` 在 game/TwinBattle 单独备双职移植。不得重派、覆盖原包、真档或冻结父本。保留候选声音，技能声暂缓。只按实际待回执处理一次，不跑 tick。

**2026-12-28 续报**：`5d31cc3a0b` 龙已回执，勿重复。[TwinTown](game/TwinTown/progress.md) 三案已合流，Walk `4d97a424…`、Solo `f74c4cb0…` 各 2,077 件，四程序集与回退已过，龙核 13 项证据。已由 `town_ship` 在原独占区接同版离线预检，未启动双职构建。另已录制 Windows 剑士第四章守晷人 20 秒，`fight_mix` 负责事件原声同步，脚本及中间件留本地。勿重复派单。

**2026-12-28 上海 · `5d31cc3a0b`。** 已核待回执，独立只读 `accept_1228_5d31` 核过剑士包、视听选稿台、双职回响修正及依赖。`restore_twins` 已交 [RestoreEcho](game/RestoreEcho/progress.md)，`town_ship` 已交 [TwinBuild](solo/TwinBuild/progress.md)，龙回读两份证据 3/3、10/10；双职实机及出包仍待同版合流。`town_join` 已停，留下三份差异；仅 `twintown_merge` 接手 `game/TwinTown` 和 `.agents/tmp/p4-game-twintown/`，保留双职与单机各自入口，先离线编译、校验与回退。勿重复派单。用户另要剑士单机战斗实录，`fight_route` 只读核对路线，龙在独立测试身份和副本中采集。勿动真档、上游、现有成品及选稿，勿运行 tick。

**2026-12-28 上海 · 城镇选稿交付。** [五款像素游戏布局研究](solo/TownLookReview/progress.md) 后，A 精简身份牌、悬停显示标签，B 卷轴侧栏，C 底部战徽，三版仅在可用动作上显示交互键。`town_build` 交还后龙执行二轮 `build` 和 `restore`，`town_capture` 同版复验 62 帧与昼夜，`town_ship` 已交[三案剑士单机包](solo/TownBuild/progress.md)（含回响入山修正）。`sound_desk` 和 `sound_check` 已交[视听选稿台](solo/SoundCheck/progress.md)：35 项含一项界面，102 段实播。勿重复构建、实拍和验收。等玩家选稿，保留备选，不提前换掉实包音频，技能音效暂缓。双职实机、跨设备与正式护石尚未验收。后续仍按 20 分钟信号核编号、独立只读验收、查实空位再分配，仅龙回执。`dd62f059f2` 已回执。

**2026-12-27 23:16 上海 · `dd62f059f2`。** 龙已核待回执，独立只读 `accept_1227_dd62` 已完成本轮信号验收，核过双职流程、两项活动和复建 87 件证据、召唤原记录 92 件、四份项目 8,260 件。此前五组已停。`twin_sword` 续 [EchoSword](solo/EchoSword/progress.md)，`echo_five` [EchoFive](solo/EchoFive/progress.md)，`echo_wire` [EchoWire](game/EchoWire/progress.md)，`echo_join` [EchoJoin](game/EchoJoin/progress.md) 均交卷。五景、双职均复现回响第 3、4 胜后入山误拒；[同一行修正](solo/TwinSummon/admission.patch)后均通过。回环、对端与独立回退核过，双职修正版副本 Walk `d0f3c561…` 与 Solo `986ced49…`，未覆盖旧包。分工已验，勿重复派发或回执，勿运行 tick。

用户要多套城镇 UI 供选，参考其他像素游戏的留白、快捷栏和互动，不复制素材。只读 `p4-walkbuild/run-walk01/Project`。`town_hud`、`town_paper`、`town_crest` 分别负责 `solo/TownHud`、`TownPaper`、`TownCrest` 三版布局；`town_enamel` 和 `town_frames` 在 `TownEnamel`、`TownFrames` 交 13 枚图标和主题控件；`town_join` 独占 `TownJoin` 合流。`town_build` 在 `TownBuild` 唯一构建三案预览，`town_capture` 在 `TownCapture` 唯一隔离实机截图，`pixel_ui_review` 在 `TownLookReview` 参考实机并复核。切换本次有效，用户定稿前保留三套，与五个城景分开。严禁修改玩家档、旧包或根工程。

用户要逐项选背景音乐及音效，技能延后。`score_a/b/c` 各自独占 `solo/ScoreA/B/C`，三种风格分别 12 景；`sfx_action/steps/ui` 独占 `FoleyAction/Steps/UI` 对应 7 项战斗及通关、4 项脚步、11 项 UI。`sound_desk` 独占 `SoundDesk` 和 `Builds/暮铃镇-视听选稿台/`，`sound_check` 仅 `SoundCheck` 独验。试听为原创离线候选，选择前不替换游戏声音。以上各临时区 `.agents/tmp/p4-<目录名小写>/`（game 分组加 `game-`）。禁止子组改 Git、转派、巡检、回执。保留 WalkLens、.t0、在写目录及临时构建，不归档进 Git。

**2026-12-27 22:28 上海 · `c01d332aaf`。** 独立只读验收 `accept_1227_c01d` 已核五景单机包 140 件、实录 14 项及双职 [Win15Walk](solo/Win15Walk/progress.md)。`walk15_close` 已收工，以 `ready-ddr9mvch/qa-rwxorxgm` 为准；龙复核 15 项证据、12 份结果、2,065 件候选。此版离线菜单、手记、比例染色和终局矩阵通过，仍缺整场流程。此前组均已停止，无须重派旧包或预检。

本轮独立写区 `.agents/plans/p4/solo/<目录>/` 与 `.agents/tmp/p4-<目录小写>/`，只读 `.agents/tmp/p4-win15walk/ready-ddr9mvch/Project`（`e81a24b1…`）。`twin_sword` → `TwinSword` 默认剑士普通线；`twin_summon` → `TwinSummon` 新建召唤桥钟线，分别从新档验证四章、单人终局和读档。`twin_mist` → `TwinMist` 雾渡夜航；`twin_lantern` → `TwinLantern` 百工灯会，分别补双职活动整场、首胜与重开。`restore_twins` 独占 `game/RestoreTwins` 与 `.agents/tmp/p4-game-restoretwins/`，从 Git 复建至同版。只用临时合成档，修补仅供差分复验，勿动上游、实档或成品，不启动 Unity / Player，不开放 J35、D1-Check、双影联机或正式护石。下一轮先看实绩和真实占位。

**2026-12-27 21:56 上海 · 五景剑士起步比例已修，实录已交。** `dac5fa3391` 由新只读会话 `accept_1227_dac5` 独验。用户限定角色比例；研究暂停已解除，镜头、速度、操作、存档均沿用原版，`WalkLens` 不接入。`walk_art` 以站姿重制 290 个运动槽，[WalkScale](solo/WalkScale/README.md) 验过 17,400 种合层，侧身头部 61×54。`walk_build` 仅替换七件美术，构建 `run-walk01`；`walk_qa` 用同一版可执行文件实录南门，龙目检起步、折返、收步连续帧。新旧对照及全景均为 416 帧，证据 14/14。`Builds/暮铃镇-城镇行走实录-20261227-215207/` 两段 MP4 和对照图，配套 [五景单机修正版](solo/WalkBuild/progress.md) ZIP `572e34e6…414773d8`，勿再派同版录制或构建。

双职开发本 [WalkJoin](game/WalkJoin/progress.md) 为 Summit 加七件图集及两件染色数据，2,065 项 `7a043065…`，18 项证据相符。`win15_ready` 已生成候选 `e81a24b1…` 并核过回退，随后失去工作区访问并停止。现仅 `walk15_close` 续 `solo/Win15Walk` 和 `.agents/tmp/p4-win15walk/` 的 `qa-7q04v2cq`，以此版补双职离线入口预检，未获实机验证。暂不启动双职 Unity 构建，不动真实存档、成品或上游；J35、D1-Check、实体双机和正式护石仍待验。后续仅按脚本实际待回执处理，勿重复。

**2026-12-27 20:07 上海 · 五景剑士城镇步态，先查再改。** `fd48b743d3` 独立只读验收 `accept_1227_fd48`：核过五景包、Join15 与 Extend15 的 58 项证据和五层增量；此前十页五景截图没有覆盖连续行走。`e4fd40ef` 已推送核对。Join15、Extend15、V20Cooldown、V20Recover、Win15Ready 已收工；双职预检仍为 Mirror 父本，不可报实包。只认 status 现存信号，不重复回执。

用户指出五景剑士走路失真，要求先让子智能体自行搜索、详细研究 DNF **端游城镇**，然后再修改。`dnf_walk_frames`、`dnf_walk_controls`、`dnf_walk_camera` 在 `solo/WalkResearch/` 分别核画面、操作、镜头。只做机制研究，外部参考图不入库。龙先核 `.agents/tmp/p4-walkreview-19495/contact.png`、实包源和研究结论。分析完成前 `walk_art`、`walk_build`、`walk_qa` 暂停。修复从只读 `p4-ui-hub/sword-revtwq0e/Project` 分出，禁止用根 J07 或双职预检顶替，不动成品和真档。以站街→起走→折返→停步的实包连续画面为验收依据。

**2026-12-27 19:40 上海 · 用户问进度，补位。** `accept_1227_1935` 只读复核 Join15。`game_join15` 已停，仅 `join15_close` 续 `game/Join15`：Market → Party 1,921 → Town 1,984 → Mirror 2,063（`b8567011…`）已合，末层四组编译、回退和两份 QA 10/10 通过，续验手记、夜航、试衣镜、路线、单人和旧团本。等同版证据与清单完成才签。`game_summit15` 独占 `game/Extend15` 预接 Mirror → Pace15 → Summit15，留意 JournalHud 与市场版面板、RaidFighter、TrialCaster 三处双改，父本变化重新核验。`win15_ready` 仅 `solo/Win15Ready` 预检独立双职单机入口与构建，暂不出包。

原 [V15/Fix](game/V15/progress.md)、[TownMod](game/TownMod/progress.md)、[Pace15](game/Pace15/progress.md)、[Summit15](game/Summit15/progress.md)、[V20Trace](game/V20Trace/progress.md)、[V20Budget](game/V20Budget/progress.md)、[V20Workshop](game/V20Workshop/progress.md) 已交，核四份证据 76 件、手记两份实物、预算两表和工坊增量。`v20_cooldown` 在 `game/V20Cooldown` 核实提前清房余冷却多 425 ms；`v20_recover` 在 `game/V20Recover` 做胜局和样品跨进程恢复。各组临时区 `.agents/tmp/p4-game-<目录名小写>/`，构建准备 `p4-win15ready/`。502 后已续派，下一轮核实实际状态再补。禁转派、写 Git、巡检回执、触真档、成品和上游；不启动 Unity 或 Player，不开正式护石。既有五景剑士包仍为当前可玩包。

**2026-12-27 19:18 续报**：`restore_next` 已完成 [RestoreNext](game/RestoreNext/progress.md)，按 Git `23da8d14` + 两层显式 Merge14 输入，7 个开发本、12,909 件文件和 7 份清单全部回读一致，随 Merge14 归档。原 `source_archive` 和接手人均不再占位。

**2026-12-27 19:17 续报**：[Merge14](game/Merge14/progress.md) 组已结束，龙复算 14 项证据均相符。V15 `b57ad87a…` 修订版原组回报已过单人 252、双端 30 组、156 轨、大厅 11、手记 3,050、夜航灯会、旧档回退和原团本重连，已交 `game_join15`，等原组补齐脚本与证据再归档。合流只用修订版。

**2026-12-27 19:13 上海 · 继续后续版本，已交五景剑士包。** `23da8d14` 已推送核对，Git 还原 V11–13 共 4,961 件通过。单机 ZIP `90b9647f…8136716e` 已核，`Player/Campaign.exe`；下列本体开发不在该包里。`a7d67c2e0c` 的只读验收是 `accept_1227_130x`，以脚本状态判断回执，勿重复。下次新信号仍先核编号，新开只读验收后再看空位。20 分钟一次。

- `game_merge14` 核 V14 → [Hub](game/Merge14/Hub/candidate.sha256) → [Market](game/Merge14/Market/candidate.sha256)；龙复算两层 84 + 17 项及完整清单相符，第二层 `460f6e54…` 1,917 件，组内回报双职、寄售、灯会 270 组叠层和回退已过。`game_join15` 唯一合流：Market → Party（首层 `9424259d…` 1,921 件，联编复验中）→ 已核的 TownMod（含 SkinJoin，勿再贴）→ 验过的 V15 修订版。后两层等原组确认。照 V13 / V14 共同祖先逐处合并，特别是 Party 与演武的四处远征文件、菜单和存档。
- `game_townmod` 续三类外观和镇景共存。`game_v15` 续演武，原 `c2d72a24…` 中离队后单人终击 X 误开回看导致 Z 不领奖；[修订](game/V15/Fix/candidate.sha256) `b57ad87a…` 只改 MirrorPairEntry.cs，待验。两个 overlay 均对 V14，勿串贴。`game_summit15` 做单人终局六手令、蓝耗和改键；`game_pace15` 扩展手记挑战 / 轻松筛选，复用引路。两项独立增量均等 Join15 同版再合。
- `v20_trace` 在 V15 复验首枚操作窗口和兼容差分，`v20_budget` 接实际胜局、保底及非远征零份，`v20_workshop` 接三槽、预设、转换和切换冷却。仅隔离测试；未过 J35 和 D1-Check，不开正式掉落及技能改段。`source_archive` 已停，仅 `restore_next` 续 Git 还原及额外层验证。
- 上述独占区为 `game/{Merge14,Join15,TownMod,V15,Summit15,Pace15,V20Trace,V20Budget,V20Workshop,RestoreNext}` 和各自 `.agents/tmp/p4-game-<目录名小写>/`。禁动上游、真档、成品及根工程；各交可回退增量、实测和说明，不转派、不写 Git、不巡检、不回执。待验收后由龙归档已完增量，暂不纳入 `.t0` 与在写目录。

**2026-12-27 19:02 上海 · `a7d67c2e0c` 恢复**：503 后原七人按原范围续接。[旧合成档](solo/WinSword/QA/Summit/progress.md) v6 迁入→终局首胜→v7 重开已过；[V14](game/V14/progress.md)、[HubJoin](game/HubJoin/progress.md)、[SkinJoin](game/SkinJoin/progress.md)、[Party](game/Party/progress.md) 已交，龙核 54 项证据无差异。以上五人已结束，勿重派。

- `game_merge14` 负责 `game/Merge14` 与 `p4-game-merge14`；先在 V14 合 HubJoin，首层 `1c7e36b9…` 1,905 件，继续离线复验后接 Exchange 与 ExchangeJoin。`game_v15` 只在 V14 上合双影馆，独占 `game/V15` 与 `p4-game-v15`。`game_townmod` 独占 `game/TownMod`、`p4-game-townmod`，用 V14、SkinJoin 及 P91 接三类本机外观共存、镇景包和回退。均隔离、禁改上游和单机包、严禁触碰玩家档。先核各自实际交付，再由唯一合流人按共同祖先接外观、组队同步与演武。保留测试和正式发布的区分；真人、独立双机及 J35 未验。

**2026-12-27 14:00 上海 · `a7d67c2e0c` 续核**：正式候选 [QA](solo/WinSword/QA/progress.md) 隔离 D3D11 自动输入十页五景、四章 16 胜 Lv50、终局六段、7 次保存读回通过，原包 137/137 未变。`qa_close` 已结束，仅 `qa_summit` 补旧档迁移到 `QA/Summit`。归档 `cc5f7a2` 已推送，补齐 [V11–13 还原](game/Restore/progress.md) 及 [72 路](game/V11Routes/progress.md)。[双人寄售入口](game/ExchangeJoin/progress.md) 已交 78 项同机回环，须移植到后续双职整合本。`game_mod` 已停，只有 `skinjoin_close` 续 SkinJoin。`game_party` 在 V13 副本独占 `game/Party` 接 P79+P81 组队换招，和寄售的大厅改动在合流时核对。`game_v14` 已交可读 `b13a654c…` 1,836 件，继续封存；`game_v15` 独占 `game/V15` 和 `p4-game-v15` 复用 P85–90 等接双影馆。`game_hub` 仍独占 HubJoin。优先接双职界面与灯会，后叠外观、联机；保留各自版本档案和回退，不合并单机专用入口。下一轮核实新成果及真实会话状态，勿重复派工。

**2026-12-27 13:45 上海 · `a7d67c2e0c`**：`accept_1227_130x` 独立只读验收。五景版 `run-uzww46nv` 原版 D3D11 到南门，原始 137 件与发布目录、ZIP 的 Player 一致，三个打包检查均 140/140。ZIP `90b9647f…8136716e`。仅 `qa_close` 在独立副本 `journey-69ivvbe8` 复验本版十页、换景、保存退出、16 战 Lv50 和结局重开。旧版结果不转记本版，真人、实体双机和 J35 未签。每 20 分钟先确认待回执，再新开独立只读验收，龙核真实空位后补派并回执。

开发父本 [V11](game/V11/progress.md) → [V12](game/V12/progress.md) → [V13](game/V13/progress.md) 已交离线版。`game_v11` 仅取既有 72 路输出补 `game/V11Routes`；`game_v14` 从 V13 `c937cfff…` 接百工灯会到 `game/V14`，签出才接 V15；`game_hub` 从 V13 移植双职十页五景至 `game/HubJoin`，保留双职和多人入口；`game_mod` 从 V13 适配 [角色外观](game/Skin/progress.md) 后接 M-NPC 至 `game/SkinJoin`，M-TOWN 等 V14 和 M-NPC；`game_exchange` 从 Hub 和 [寄售](game/Exchange/progress.md) 接多人入口、客端及重连至 `game/ExchangeJoin`。均在独立的 `.agents/tmp/p4-game-*/` 写入，分别交可复用增量、测试证据与回退。各线不得覆盖上游、根、单机包、真实档，禁止转派、提交、巡检和回执。后续由龙核对双改点再派唯一合流人。

**2026-12-27 上海 · `b25ce1ce45`，后续指令：先归档已完工作并提交推送，单机包与本体开发并行。** `accept_1227_1224` 检查后原组有停工，已接替。现以本段优先。龙每 20 分钟核对信号、独立只读验收、检查实际会话与实物，再补空位；停止的旧人已有接手时不重派。`J34` 的开发底本与 `Hub` 的剑士演示候选分开，根工程仍是旧 J07。

- 已核 [Hub 同版记录](ui/Hub/progress.md)：`sword-revtwq0e`，清单 `c86bbd653114…`，1,557 项，十页、五种镇景、四组离线编译与回退齐。`build_close` 独占 `solo/WinSword/{Build,Guide}`、`p4-win-sword` 及新成品，`qa_close` 独占 `solo/WinSword/QA` 与 `p4-sword-qa`，以同一份 raw 清单实测。旧基础包不交付。当前归档仅证明源码合编，不能代替实包、真人或双机。经济复验见 [Ledger](ui/Ledger/progress.md)。
- `j34_archive` 归档 J34/G12 既有证据，`source_archive` 只在 `archive/` 组织可独立还原的源码。发布放行仍看 J35 的真人与独立设备条件。
- 本体并行单：`game_v11` → `game/V11/` 以 J34 接挑星、远岫和四章可回访精英，验证原配与旧路线；`game_v12` → `game/V12/` 取 V11 副本接技能学习、装配、召唤手令和手记冲突；`game_mod` → `game/Skin/` 取 J34 接本机皮肤选择、旋转、肤色、换武器与还原；`game_exchange` → `game/Exchange/` 取 Hub 同版副本接双人寄售、并发撤单、断开续办与邮件防重领。各自只写对应新目录与独立 `.agents/tmp/p4-game-*/`，交接线代码、离线证据、回退与进度。冻结输入、根工程、玩家档及单机包均不可改，禁转派、提交、巡检与回执。先验实物再由龙协调合并，不在预制阶段提前打开正式开关。

**2026-12-27 12:12 上海 · `b84bed8e0f`**：用户指定同一 Windows 剑士单机包必须含 [全部界面](ui/README.md) 及五款可切换主镇。龙只巡检、补位、回报；`sword_build` 独占构建打包。`accept_1227_1209` 核过 J34 `a75543b2…` 1,488 项、G12 核账 1,650 项和 `run-qzimnut0` 原始构建 137 项。构建组实包验图 174/174、D3D11 到南门。此基线尚未装齐界面，不交付。J34/G12 收尾记录待补。

限流后续派 8 组，按下列**当前独占范围**接续，不要另唤已被接管的原人。先验 `ui_hub` 全量合编、`town_switch` 四款正式资源和切换，再交 `sword_build` 新构建 → `sword_qa` 同版实包回归，缺件不算签出。单机包不以多人互购和实体双机为前置。

- `ui_hub`：Hub、Character、Items、Result、Shop、Salvage、AuctionView、Mail；`ui_trade`：Trade（含单机报价页）；`ui_route`：Route、Journal；`ui_ledger`：Ledger、Economy、Auction。
- `town_switch`：TownSwitch、TownHarbor、TownSnow；`town_spring`：TownSpring、TownLantern。`sword_build`：WinSword/Build 与 Guide；`sword_qa`：WinSword/QA，仅隔离副本。工程根和 J34 基线只读。

**同轮续核 `20218f35a5` · 修订版在测。** [J30/Fix](next/J30/Fix/progress.md) 已封存 `.agents/tmp/p4-j30-fix/Project`，龙逐件复核 `candidate.sha256` 2,235 项 `69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389`、`compiled.sha256` 149 项均相符。三项修订编译、回退、J30 252 项、首胜备份恢复专项与钟线通过。已续派 `j31`、`j32`、`g11`、`j45` 各自 `next/<ID>/Fix/` 和 `.agents/tmp/p4-<小写id>-fix/`。**四份修订版证据齐后交 J33/Fix**，旧 J33 已退回，仅作对照。Windows 隔离测试的剑士已过终局并重启读回（J30 加退出修复），女召唤接测修订版。P88 最新累计预制为 `close/Project` 2,637 项 `c5a7d38a…6446`，不替换 J30/Fix。

**2026-12-26 上海 · `20218f35a5`**：独立验收 `accept_1226_2122` 逐项核过 [J30](next/J30/progress.md) 原版 `ca5f03dd…765c` 2,235 件、14 项证据和回退；J31/J32/G11/J45 同版清单 37 项匹配。[J33](next/J33/progress.md) 复现主、客首胜已确认但备份仍旧，若主档随即损坏会丢结局，**退回 J30 修订，暂缓 J34/G12**。龙复核 J33、P75、78、80、89、95 合计 93 项清单一致，P75 初查所缺 joined 证据已补齐。根工程仍 J07。

- `j30_fix` 独占 `next/J30/Fix/` 与 `.agents/tmp/p4-j30-fix/`，原件只读，合入 [首胜恢复](prep/P89/Receipt.patch)、[退出清理](solo/Player/close/CombatSliceView.Dispose.patch)、[钟线引导](solo/Resume/Guide.patch)。修订封存后 J31/J32/G11/J45 各自 `Fix/` 复跑 → J33 再核首胜恢复和支持人数。J33 通过才开 J34、G12：重建 [P74](prep/P74/progress.md) `--fix-join` 的接入步骤，须保留新三修、核对唯一 QuayWorld 修复，勿直接沿用旧 `export`、旧 `joined` 或重贴差分；[P75](prep/P75/progress.md) 须在新同版核账。J35 仍须真人与实体双机。
- 用户授权先跑单机。`solo_sword`、`solo_summon`、`solo_resume` 的 C# 全程与重启均过。`solo_player` 已停，现仅 `solo_player_close` 续原独占区及隐藏隔离 Unity/Player，剑士 16 战 Lv50、重启通过；已测退出清理修复。离线 24 包与原依赖有差异、自动按键、无图形模式，非发行或真人证据。
- 按[并行单](prep/parallel.md)核原人。P13–73 已交；P74–90、P94–99 原分支恢复后接续；P78、80、85、88 由同名 `_close` 补归档或锁定新版，`p88_close` 保留 `full/Project` 预接本 `c42dcda1…`。P91–93 已派三类 Mod 共存、连续挑战/休闲节奏和跨版单机；P100–106 已派护石隔离预制，P107–109 分别接轻耗同步、合奏跨图、单人终局手令。P95 在 P80 `db4641b2…` 上合入 P94、96–99，1,054 项离线断言通过。J35、D1-Check 正式门槛不变。双表与扩展检查均过，原表 73 任务，补图 56 节点、97 个预制来源。先按实际结果核对，勿因下列旧记录重复派发。

**2026-12-26 上海 · `181401da27`**：独立只读 `audit_181401da27` 复核 J27/J28/J29/G10/J44 共 106 项、J26 2,165 项、J44 联编布局 2,233 项无差异。龙另跑 J44 复验（6 房 12 局、300 条观察、17 项清单）。已派唯一 `j30` 集成 v0.9，曾遇 429，原人恢复后 216 源合编、252 项检查初过。**未收到冻结清单和回退前不得放行 J31/J32/G11/J45**。J44 已含 P17 与 J43 接线。J30 签收后按两张原表及 [接入细案](journey/future/README.md) 逐项开四个独占区；实体双机与真人留 J35 前同版取证。

**[P36–73 预制单](prep/parallel.md)**：已续原人 P38–57、60–66、73，新派 P37、58、59、67–72，P42/48 原人停止，现 `p42_close`、`p48_close` 唯一收尾。按会话和 progress.md 核实，勿重复派单。冒险手记 P73 → J34、技能学习 P40 → V12-Book 已各交离线包，龙核封存清单 13/13、14/14；`p36` 续做 P36/Journal 兼容预检，独占子目录，不改已签包。P38 两招四精英 8/8、72 路回放和 18 路养成通过。另见 [版本总书](../../../docs/版本详细计划书-v1.md) 和 [剑士大招核对](journey/sword-review/README.md)。版本表检查 56 节点、61 个预制来源。隔离包不是正式签出。

**18:36 续核 `de2d6a1094`**：独立验收已完成。J29、G10 交齐，龙回读清单 15/15、22/22。原 p13、p14、p17 已停，现由 `j27_close` 复跑救援归属终版、`j28_close` 收证、`j44_close` 做正式双席换图，分别独占原包。五项签出才合 J30。P33–35 已交，双职五向六肤、2,988 次离线绘制对照和作者工具 84 组试穿通过。用户授权继续开发全部后续版本；只预制未到合流前置的模块，实机和真人后置。

**2026-12-26 上海 · 信号 `de2d6a1094` · v0.8 开发候选签收，转 v0.9 第 12 批。** 独立只读 `accept_1226_de2d` 核前置，J43 原人已停，`j43_close` 补记录，龙复核 64/64。J51、J52 完成合体。唯一集成 `j26` 和七个独占验证分支 Routes、Replay、Growth、Final、Town、Looks、Pair 已交。龙按五目录逐件复算 [J26](next/J26/progress.md) 开发 2,165、发布模式对照 2,154 项一致，顶层及七份清单共 97 项均匹配。剑士 72 路、两职六路按键、18 路养成、四回响与六段、五门镇景、换装和本机双端练习均通过离线检查。v0.8 29 项开发包已交；根仍 J07，召唤测试席、逐人美术、Unity、实体双机、真人和发布验收不据此放行。

**第 12 批原人均确认开工**：`p13 → J27`、`p14 → J28`、`p15 → J29`、`p16 → G10`、`p17 → J44`。J30 先取 J28 E2 再联编 J27 HUD，P19 共享增量在 Seats 后依次核 J29、G10 与 J44，不重复贴增量。

**第 12 批共同工作单**：按 AGENTS 及 [后续依赖](journey/future/links.csv)、[远征接线](journey/future/README.md) 与两份 next 表，独占 `.agents/plans/p4/next/<大写ID>/` 和 `.agents/tmp/p4-<小写id>/`。只读 `.agents/tmp/p4-j26/Project` 五目录，父级 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。先在隔离副本按 P13–19 原目录形态应用 [固定角色席增量](prep/P19/SeatCheck/progress.md) `Seats.patch`，然后取各自分工；禁止二次换席，`Driver.patch` 仅验证。各自交可合入的实物、增量、联编与同版证据、回退和 progress.md；涉及共享文件只交差分，由 J30 一人串接。只用合成档，网络限本机回环。禁改候选、根工程、其他包和真实档，禁转派、巡检、回执、提交、发布、启动 Unity 或 Player。阻塞与结果直接报龙。

- J27 取 P13+18，六阶段与同帧 HUD；J28 取 P14 与固定席 E2，同步握手与重连；J29 取 P15，双席胜局凭据与本地持久化；G10 取 P16，入场资格、构筑重算与两次锁定；J44 取 P17，双席集结换图与返回。J30 后接 P19 适配。先核原会话，勿以目录缺失重派。J30 需五项交齐。P19 原 30 组不足以说明换房主同档去重，`p19_seats` 已实测 15 对同档 30 组、42 胜和 24 次重连。
- P13–32 已齐（`p23_close`、`p28_close` 补收尾），仅预制成果。`future_plan` 已补 [v1.2–1.5 四版细案](journey/future/adventures.md) 并更新 [版本总书](../../../docs/版本详细计划书-v1.md)。后续 53 个主线节点和 3 个可选 Mod 节点，共 23 个预制来源。`p33` 本地加载、`p34` 实际试穿显示、`p35` 双职业示例和作者工具，已按 [开发单](prep/future.md) 并行，独占各自包；[外观 Mod](mods/README.md) 正式上线安排 v1.0.x 角色、v1.3 NPC、v1.4 镇景。平台未定，不绑定商店。

**17:26 用户授权后续版本并行，已核 `future_plan` 和 `p13`–`p32` 全部启动。** 先查 [并行开发单](prep/future.md)、[接入细案](journey/future/README.md) 与 [新增依赖](journey/future/links.csv)。每人独占 `prep/P编号/` 与 `.agents/tmp/p4-prep-p编号/`，计划独占 `journey/future/`。主表与补表分别检查通过（原表 73 项；J26 后 33 节点接 20 个先行包，两者有重叠）。下轮按原会话核对交付，不按 `next/` 空目录重复派工；同版正式接线先核实已有代码和差异。

- `p13`–`p19`：六阶段、同步、结算、入场构筑、组队换图、HUD、适配联调。P19 已用 J25 复现并联编 166 源，P13–18 全齐后再跑实包，未齐时续原人。`p20`–`p22`、`p30`、`p31`：发布清单、迁移账、设置、只读安装目录存档、开发依赖隔离。`p23`、`p32` 两招和动作；`p24`–`p27` 一至四章精英，`p28` 负责公共入口与联编，已要求专属截断返蓝不误认挑星。`p29` 预检护石兼容与保底，实装待 J35。
- **v0.8**：J25 终版 `5ed7cac7…102a7d` 已核 1,998 原件，`j25_close` 只补证据已交；Replay 14 项、Trial 6 项、G09/J25 10 项均匹配。双职业六路按键到 50 级，18 路经济核账 1,650/1,650 相符。J43、J51、J52 按原人收尾。J26 仅在所有前置交验后开：先复核 J52/join.py 对 J25+J50 的六处接线及 J51 在前的顺序，J43/apply.py --joined 合并 J25/J50 后城镇，注意回阵提示，接 P07。离线试衣镜已交。根 J07，所有同版验收、实体双机、真人与发布条件仍按表。

**16:42 信号 `b3170d3c65`，17:01 续核 · v0.8 第 10 批。** `accept_1226_1642` 独立只读验收，龙复核 J23 终版 `0be22486…77d22` 1,994 项，双职首章六路、旧档与双损恢复通过；弃用 `f46f730f…`。随后 J50 定稿，龙在 `.agents/tmp/p4-j50/run-6xsufltr/` 逐件核对发布 2,035 项 `43165876…75610`、开发 2,046 项 `e3e3d1a7…79edf`，分别与 J23 + 56/67 项差分一致；两版绘制重放各 14,640 次，实图清单符合。签收开发包，缺动作暂借斜站。P08–12 已交。根工程仍 J07。

- J23 只读 → `j25` 独占 `next/J25/` 顶层与 `.agents/tmp/p4-j25/`，`j25_skills`、`j25_trial`、`j25_echo`、`j25_guide`、`j25_replay` 各管 Skills、Trial、Echo、Guide、Replay 子包和独立临时区。预演 `0f762ece…` 六路至 50 级，普通 16 战、桥钟各 14 战，未锁版。`g09` 双职三构筑零直掉复验；`j43` 按 J23 → J22 → J39/J40 → J42（取 J41）核城镇五门，保留测试席限制及双职返场朝向。各自独占同名大写包和小写临时区。八人均已核实启动，原助手需同版复跑时续派原人。
- J23/J50 双签后已核 `j51`、`j52` 在跑。各仅写 `next/J51`、`next/J52` 与 `.agents/tmp/p4-j51`、`.agents/tmp/p4-j52`。只读 J50 两版，前者复用 P08–10 接剑士 290+247 键，后者复用 P11/12 接召唤 256+120 键，并对齐 J25 四招和 HoldTicks。禁改原件、根工程、玩家档、他人包，禁提交、转派、巡检与回执。离线镜仍归 `fitting_player`。
- 两表检查通过。v0.8 开发包 23/29 已交，J25、G09、J43、J51、J52 五项进行中。等五项交验，加已交 J24（本机回环）及 J39，再开 J26 合流与同版复测，含 P07、18 路双职养成、剑士 72 路、五门和换装。美术签出、Unity 实机、实体双机和真人体验另验。

**16:32 信号 `2a227ad9e7`**：独立只读 `accept_1226_1632` 复核 J23 初版 `f46f730f…d677dc` 1,994/1,994 项，同版 Replay 证据 11/11，双职三路 6/6 至 Lv10，重试救援、迁移双损、换席与资源通过。**初版不放行**：J23 正修召唤职业提示和战斗左跑相差 4 格；Checks 已接 GroundFrame 捕获，Replay 与 Checks 需按重新锁定的指纹复跑，J50 已知会。龙核前轮 10 个制作分支均在运行，P08–11 有初稿，P12、试衣镜与 J50 制作中。无空单，不重派。J25/G09/J43 等 J23 终验；J51/J52 另等 J50。

**2026-12-26 上海 16:12 信号 `1398ff4a88`，16:29 龙核实 10 个制作分支在跑。** `accept_1226_1612` 独立只读验收核对 J16/G50 各 1,924 项、J20 最终补丁、J21、G08、J38、J57，J23 前置通过。J22/24、J39–42、J46–49、J53/54/58 已交。初验缺 J55/56 记录，随后 `j55_close` 补 J55 三项指纹、交叉比对 5,949/5,949；J56 交二版隔离证据，龙核 8/8。两包开发接线放行，未代填美术签出、实机或真人验收。J24 为本机回环。两表 73 项、18 批、峰值 20。旧 90 级为历史证据，现上限 50。根仍 J07。

- `j23` 独占 `next/J23/` 顶层与 `.agents/tmp/p4-j23/Project/`，顺序 J16 新副本 → G50 → J20 → J21 → G08 → J38 → J57。中间版 1,967 项，尚未锁定。召唤首章只在验证 IsCurrent 后首拍前挂一次 SummonGear.Attach。先限测试席，接 C3 镇内站走跑。`j23_replay` 只写 `next/J23/Replay/` 及 `.agents/tmp/p4-j23-replay/` 验首章三路、救援与重试，`j23_checks` 只写 `next/J23/Checks/` 及 `.agents/tmp/p4-j23-checks/` 验迁移、双损、切角和资源。J23 明确冻结指纹后两人只读同版复跑，若停止续派原助手。
- `j50` 仅 `next/J50/` 和 `.agents/tmp/p4-j50/`，同底独立副本接换武器、镇内战斗绘制、五向站街和六肤色，发布/开发分验。`fitting_player` 收尾离线试衣镜。P08–12 各一人独占分层源图，名单和边界见 [预制单](prep/README.md)。旧候选、共享树和真实档只读，全部禁提交、转派、巡检与回执。
- **下轮**：核三方 J23 最终同版后再开 J25、G09、J43；J43 按 J22 → J39/J40 → J42（取 J41）叠包。J23、J50 双通过再开 J51/J52，先查 P08–12。J26 接双职、城镇、换装、P07 与 J24 的开发证据。按实物和运行名单补位；真人后置。

**14:54 信号 `63371f4764` 已核对并回执。J19 开发验收已通过，v0.8 第 08 批已启动**：J20、J21、J22、J38、J39、J40、J41、J42、G08，各自独占 `next/<ID>/` 与 `.agents/tmp/p4-<id>/`。`accept_1226_j19` 核对 J17/G06/G07 三份输出清单共 29 项存在且哈希正确，全部对应 J16 `f58242db…c4d60`；P07 最终图集实物复验也已通过。J19 签的是开发候选，不是发布放行。J20 需补主备同时损坏时的恢复/新建出口，禁止覆盖原件。根工程仍 J07，J16 未合回。完整裁决见 [J19](next/J19/progress.md)。

**12:52 信号，13:04 龙放行 J16，已开第 06 批。** `accept_1226_1252` 独立复核构建输入 1,924 项、播放器 154 项、回退包 1,787 项一致。龙复算工程零差异。Unity Windows 返回 0，`player.sha256` 摘要 `43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b`。单路 16 房 36 笔到 90 级、40 次读档、终局重进与防重领、v4→v5 和旧版防写通过。旧 M2 来源警告保留，战役配方有来源。依据见 [J16](next/J16/progress.md)、[Checks](next/J16/Checks/progress.md)、[Audit](next/J16/Audit/progress.md)。

第 06 批唯一只读输入 `.agents/tmp/p4-j16/Project/`，`built-input.sha256` 摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。`j17` 72 路及 288 份逐招记录，`g06` 三路经济压力，`g07` 三构筑差异，均已逐一确认运行，独占 `next/<大写ID>/` 和 `.agents/tmp/p4-<小写id>/`。三包同版通过后龙才做 J19 开发验收；再开第 08 批。P01–07 原七人也均在跑，等 P04–06 实图齐再查 P07 实物联验。正式工程仍是 J07，勿拿它替代 J16。试玩依旧后置。

**12:55 龙 · v0.8 可提前做的七包已派。** 使用独立预制区 [prep](prep/README.md)，先查原会话和实物，不能按 `next/` 空目录重派。`ring_fx` P01 阵光、`quay_signs` P02 五门和往返路标、`pet_motion` P03 伙伴动作、`mine_fx` P04 铜矿、`rift_fx` P05 裂谷、`court_fx` P06 深庭、`chapter_fx_bridge` P07 三章特效接线。P04–06 齐后由原 P07 对实际三套图集复验；J19 之后 J40/41/42、J21 和 J26 按表复用。此前不写候选或改动 J16 的放行条件。

J16 源码与表已锁，`candidate.sha256` 1,924 行，摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。两助手均收到同版指纹并在复验。J16 报 152 个 C# 联编通过，构建与完整核验未交齐。旧 M2 `Config/Item.csv` 的断门锋在旧表无配方，战役 `Config/Campaign/Recipes.csv` 已有 `gate_shard:1`；旧表引用检查与实际战役配方核验分开记录，不能将旧表全检记为通过。

**12:32 信号，12:47 龙复核：第 04 批 11/11 已交，J16 已开。** 独立只读 `accept_1226_1232` 先核齐 10 包，指出 J09 的 LandmarkHud 未与最新联编对应；原 `j09` 已补 J10→J09 联编和 progress，龙比对 `verify-2tuikpt0` 的两套 Assets 26/26 及 `Checks/assembled.sha256` 41/41 完全一致。11 个原分支均 completed。`j16` 独占 `.agents/tmp/p4-j16/Project/` 和 `next/J16/` 顶层合入与构建。按 J10 apply → J09 apply --with-j10 → J15 再接养成，勿重接桥。`j16_checks` 独占 `next/J16/Checks/` 新档到终局重进，`j16_audit` 独占 `next/J16/Audit/` 验证交叉接口、迁移和资源。两助手先备入口，源码和表就绪后若助手已停则续派原助手同版复验。龙核实三方同版输入、构建、回退与结果，J16 通过后才开 J17/G06/G07。试玩仍后置。

**主城最新决定**：只设暮铃镇一座主城，装修随剧情改变；部分特殊副本经传送阵切独立小型聚落入口地图。`town_design` 已交 `docs/暮铃镇演变与特殊副本入口.md`、详细计划、视频复盘后续计划及 `journey/next.csv`，含 J40–45，59 项 18 批峰值 11。设计完成，尚未实装。用户截图中除策划 4.0 外的 8 条旧聊天已核；4 条归档，另外 4 条由 `.agents/tools/dispatch-3m.py` 通过 `close35.py sidebar` 仅重试核准的原会话，变动则保留。勿批量归档其他聊天。

**12:22 独立验收 `accept_1226_1222`**：第 04 批 11 人逐一确认运行，尚未齐交，无空位。J02B 局部 9 路已见冲锋，待全量；G04 局部 119 项通过。两表已更新，试玩留到第 16 批。J16 接线备忘：J09 和 J10 均接入后再加轨铜原址桥接 `OpenForgeMaterialMap("rail_copper")`；J15 使用 J09 的 `Rumors` 和 `TrackRumor`。后三章共享 `ChapterSpawns.csv` 和 `BattleReport.cs` 按章分行合入，保留各章修正。

## 2026-12-26 上海 12:13 · 最新指令优先：完成度优先，试玩后置

用户明确「试玩大可不必，可以后期统一，目前主做项目完成度」。停止 J08 及其四个分支，后续巡检不再派试玩。J08 和 J18 并入后期统一体验清单，保持未验，不阻断开发，不算已通过。依赖按开发表执行；J19 只出开发候选，正式体验放行另计。开发中继续做必要的编译和规则检查。12:02 巡检 `accept_1226_1202` 已核实 J07 构建、首章 6/6、路线 72/72、首领观测记录 288/288；首章二相实际出招仍需补强。以 J07 直接启动 v0.75 第 04 批。

**第 04 批公共派单**：D:/dnf，按 AGENTS、`docs/策划4.0-视频复盘与后续版本计划.md` 与 `docs/策划4.0-90级养成与版本计划.md`、`.agents/plans/p4/journey/next.csv` 和 `next-growth.csv` 对应行做可玩的实际功能。唯一只读版本 `.agents/tmp/p4-j07/Project/`，`built-input.sha256` 在其父目录，摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。独占写 `.agents/plans/p4/next/<大写ID>/` 和 `.agents/tmp/p4-<小写id>/`，不改候选、根工程、原表、其他包或共享记录。局部补丁使用相对工程路径、可应用到 J07；新代码/资源保留相对路径；优先独立模块，注明必要接入口。自主定稿，只用原创及项目资产，发现接口交叉直接与相应同伴协调。使用合成档，做必要的隔离编译或规则验证，写 progress.md 说明集成顺序、已有证据、未验和回退。禁动玩家档、启动 Unity/Player、提交、转派、巡检和回执。完成直接简报龙。

职责：`j09` 镇景传闻与原址，`j10` 装备来源链，`belltempo` 独占 J02B 首章首领出招节奏，`j11` 铜矿、`j12` 裂谷、`j13` 深庭各管本章交战反馈，`j14` 技能声画装备图标与设置，`j15` 单人结局，`g03` 固定构筑与上限、`g04` 精炼、`g05` 回响和追件。**第 04 批 11 包均已确认启动，交齐并核验后才合入 J16**。J02B 临时区为 `.agents/tmp/p4-j02b/`。养成按 G03 → G04 → G05 接入，G04/G05 共用 v5，核对旧档与升级一次。巡检先查这些原分支，再查实际交付；勿按旧 J08 依赖重开试玩。`deferplay` 负责更新排程和两份计划。下方旧进度仅留档。

**12:16 龙已接回 J07**：合流前五目录 1,767 项与 `source.sha256` 完全一致，依 `next/J07/changes.sha256` 仅更新 28 项、新增 20 项；合流后根工程 1,787 项与只读候选指纹逐字节一致，战役双导出和旧表校验均通过。旧版留在 `.agents/tmp/p4-j07/source.zip`，勿对根重复合入。J16 应从 `.agents/tmp/p4-j07/Project/` 五目录复制新副本，不从 `source.zip` 或旧 Builds 起步。12:02 信号已由龙回执。

## 巡检规则（上海 2026-12-27 更新）

每次手动或 20 分钟定时巡检，龙新建一个独立子会话 `accept_日期_时分`（同分钟用序号区分），不复用上次的会话。同一信号只验一次。给它当前任务表、实际成果路径、日志和待验范围；只读查证，结束直接回报龙「通过 / 待验 / 阻塞」，不另行派工、写文件、回执或代填真人记录。龙核对结果、真实在跑名单和依赖，按授权补位，合流和打包交专人。无变化也按周期验收，避免重复派单。对用户少发消息，重点报阻塞和里程碑。

## 2026-12-26 上海｜v0.71 首批实施

**11:52 巡检：J07 已启动同版复验。** `accept_1226_1152` 核实 `.agents/tmp/p4-j07/Project/` 五目录 1,787 文件与 `candidate.sha256` 一致，摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。`j07` 构建中，已续派原 `j07_replay` 和 `j07_checks` 执行回放及首章检查。下次先查三方实际运行与证据，勿重复启动。若 Unity 改动元数据，核实最终指纹及差异。三方同版通过后才开 J08。

**11:42 已过首批门槛。** `accept_1226_1142` 独立核齐八包，已回执。龙负责 J07 最终合流判定，按最新授权委托 `j07` 独占 `.agents/tmp/p4-j07/Project/` 工程、副本构建与 `next/J07/`（不写下列子目录）。`j07_replay` 仅 `next/J07/Replay/` 与 `.agents/tmp/p4-j07-replay/`，`j07_checks` 仅 `next/J07/Checks/` 与 `.agents/tmp/p4-j07-checks/`。两个助手先备入口。**下一步**：待 `j07` 明确源码与双表就绪，再通知原两助手用同一副本只读复跑；若已结束，使用 followup_task 续派原助手。核对构建与回放输入指纹、首章验收后才开 J08。不要把入口准备完成、上版根工程通过当作 J07 通过。旧会话 82 个已核定，归档见 `.agents/tmp/session-archive-1226/`；写锁由调度脚本按冻结名单重试，勿重复派归档任务。

两棒计划已完成：`videoplan` 交付[视频复盘与后续版本计划](../../../docs/策划4.0-视频复盘与后续版本计划.md)，`growth90` 交付[90 级养成与版本计划](../../../docs/策划4.0-90级养成与版本计划.md)。11:02 巡检仍在 planning；主会话复核基线和空位后已切回 ready。首批任务由 `j01`–`j06`、`g01`–`g02` 分别承接同名大写 ID，优先查实际状态，未交进度文件不能判空。主会话并行补上一批缺失的菜单与 HUD 接线，待八项交齐再做 J07。

**下次允许实施的巡检**：先看用户最新指令。合读 [J 旅程表](journey/next.csv) 与 [G 养成表](journey/next-growth.csv)，运行 `python .agents/plans/p4/journey/check_next.py`，逐项核对 `next/<ID>/progress.md`、实际交付和在跑名单。无依赖的首批为 J01–J06、G01–G02，每项一人；尚未派出时按视频复盘末节公共提示词加任务行派发。其余任务只在所有前置交付经核验后接续。J07 同时收八包。阻塞项优先补位；不为凑人数跳过依赖、重复派发或代填真人记录。主会话承担标有“主会话”的合流与验收，其他人只写自己的 `next/<ID>/`。脚本只检查排程、目录和依赖结构，不判任务完成。收到本次信号后依其参数回执一次。

Windows 任务 `DNF-AutoDispatch-3m` 保留历史名，周期 `PT20M`。运行 `python .agents/tools/dispatch-3m.py status` 可查。`planning` 期间只记变化；两份计划完成、主会话核对依赖和写入边界后才切 `ready`，下一次巡检按最新授权执行。仅回执当前信号，不把回执计作派工。

首批只读输入：本机 `.agents/tmp/p4-baseline-1226/source.zip`。将 `sources.sha256` 的 SHA-256 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8` 作为基线标识。已核 2,562 项，含工作树的五个工程目录（Assets、Config、Packages、ProjectSettings、Tools）、P4 原工作包、B 的 Assets 及回放用 M4 夹具。不含真实玩家档和构建。项目文档与两份任务表另读实时版本。主会话在派工前检查基线仍适用；每人只在自己包下临时解压所需文件，重跑使用隔离目录，不能在快照内原位更新。新候选留新指纹，不复用这个标识宣称实测通过。

## 上一批工作归属（40 岗，接续时先查已有成果）

| 独占包代号（依次对应右栏） | 已分配内容 |
| --- | --- |
| `roster`、`wardrobe`、`saves` | 角色席位、外观、旧档迁移 |
| `hero`、`sword`、`slash` | 剑士动作及追加 `mobility` 包、十招练习、剑光 |
| `summon`、`mageart`、`familiar` | 召唤试炼、召唤师动作、召唤兽 |
| `mine`、`rift`、`court` | 二至四章战场 |
| `monsters`、`monsterfx`、`beast1` 至 `beast4` | 战斗表现、首章特效、各章怪物动作 |
| `boss1` 至 `boss4` | 各章首领的预警、机制与反制 |
| `residents`、`portraits`、`guide`、`story` | 居民对话、人物图集、导航、镇志 |
| `codex`、`bounty`、`forge`、`report` | 怪物图鉴、委托、工坊、战败复盘 |
| `finale`、`raidart`、`lan`、`lobby`、`duel` | 单人终局、合作演出、传输、大厅、双人战斗 |
| `config`、`routeqa`、`regression`、`artqa`、`journey` | 导表、路线、兼容、美术检查、完整路线 |

上述为交付归属，不代表已合流或实机通过。`hero` 追加的大跳与两职业位移尚待联编、回放和实机；`finale` 以包内最新 `FinaleStage.cs` 为准。主会话负责共享文件与最终接入。

## 上一批公共约定

2026-12-26 上海。用户本轮指定 40 人自主决策，稿件由经手人选定可改版本，非用户亲验。每行与下列公共指令合并即为可复制任务。主会话负责根工程合流、入口、构建、烟测及共享记录。旧任务与旧选稿流程不自动执行。

公共指令：D:/dnf；先看项目规则。每人仅写 `.agents/plans/p4/<代号>/` 与私有临时 `.agents/tmp/p4-<代号>/`；组内 `Runtime/` 放将被主会话复制进正式工程的运行 C#（不放测试、无 meta），`Resources/` 放 Unity Resources 下的资源（路径从 `P4/<代号>/` 开始）；其他测试、可编辑源稿、验证记录放各自包内。既有源码和候选只读，基准 `B=.agents/tmp/m4-sound-win64/Project/Assets`，主会话正接回 B，不依赖根目录动态变化。直接完成可用成果，自己作决定、不转派、不改共享文件、不开 Unity 编辑器或 Player、不动用户档或系统设置、不提交。只使用原创或本项目自有资源。验证后写短 progress.md 含 API/接入点/结果/限制，发简短消息。优先交付可接线版本，完成即可回报。

Runtime 用 Unity 2022.3 C#，同程序集，无额外依赖。若派单为「页」，在 namespace DnfPixel.Adventure 内新增 sealed partial class M4Game 的 `void Draw代号(Rect area)`（代号按派单大写开头），父级提供 900×450 逻辑区，坐标相对左上角，已 BeginGroup；中文 IMGUI，按钮可点，必要时滚动，使用自身前缀字段防撞。父级在镇内冻结游戏、提供返回、关闭和页签，不要自己接输入/生命周期；读取 game、world、keys 等真实状态，禁直接写档。若派单为「图」，交 Resources/P4/代号/ 下透明 PNG（或指定背景），主会话用 Resources.Load<Texture2D> 及 Point 无压缩采样；同时给预览与尺寸、帧序。依赖 B 或仓库已有稿，各组先并行，主会话按接口串联，交互依赖需主动发消息约定。单人存档、联机沙盒分离。
