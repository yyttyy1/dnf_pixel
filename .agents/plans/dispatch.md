# 项目调度 · 2026-12-25

## 23:18 上海 · 声音候选只读打包

`2ec673ea1d` 于 23:12:43 已确认，回读无挂起。新增一单：`sound_candidate_delivery`，依赖 [M4-B 非开发候选](m4/sound-win64/progress.md)和已释放的展示页。可复制提示词：`D:/dnf，按 AGENTS 与版本计划 §9.5，只读 m4-sound-win64/Player，按 m4/sound-win64/Player.sha256 的 128 项打本地 ZIP，完整解压核对并使用 v1/distribution-check，过后再添加单独的音乐设置入口；保留原普通试玩和 GM，注明无设备及真人待验。独占 .agents/backups/m4-sound-20261225-231118/、.agents/tmp/m4-sound-delivery/、.agents/plans/m4/sound-delivery/ 与 .agents/plans/review-next.html。不上线、不改旧包和正式工程、不启动 Player 或 Unity、不转派或提交。` 该包不等于 M4-D。

[剑技输入组](sword-soul-skill-options-20261225/input-branches/progress.md)已交 30 组、719 条隔离回放；仍在等 `skill_cue_fix` 完成逐条声画验证，交齐后再合，不重复派单。`monster_skill_fx` 仍在做回放，NPC 和女召唤师沿用原选稿聊天。

## 23:07 上海 · 独立角色选稿、首章怪物、GM 与声音候选

`e31d5947be`、`b991716a03` 分别于 22:46、22:55 已回执。23:02 信号 `967abfa0da` 对应 [GM 开发练习](m4/gm-build/progress.md)交付；两次启动均仅本地绑定、无 UDP，设备不可用时静音。入口组 `gm_npc_index` 已同步[试玩](review-next.html#gm-practice)及[选稿索引](selections/README.md)，不含真人验收。正式试玩仍是 20:15:34。

用户新增两条**独立聊天**：[村庄六位 NPC](codex://threads/01a2adb4-78bc-7250-a8bf-d665808bff33)沿用用户回复「继续」的分支，铁匠、吟游诗人、杂货铺老奶奶、女魔法师、村长、村庄剑士各 A/B；[女召唤师](codex://threads/01a2adbb-1b93-7ab0-bd01-3c8014dd7b1a)是新可玩角色，交两套可编辑模型、站街初稿及同尺试摆。独占 `.agents/art/production-v1/` 下 `npc-v01/`、`summoner-v01/` 以及 `.agents/tmp/` 同名目录。首次只出稿，不擅自扩动作或接入；不重复开会话或代写回执。两份原派单保存在 `.agents/tmp/session-archive-1225/` 的 `npc-brief.md`、`summoner-brief.md`。

可复制提示词：`D:/dnf，读 AGENTS.md，按本节一行执行。只写表内独占目录与 .agents/tmp/ 下对应私有包。复用已交资产与规则，交可复验样稿/数据、progress.md 和限制。正式工程、原包、玩家档、数值、时钟只读；不转派、不代选、不自行发布或提交。只有声音构建组在专用副本启动 Unity。` 剑技根 `sword-soul-skill-options-20261225/`，交付后按[送选前缺口](sword-soul-skill-options-20261225/sword-soul-skill-preview/gate.md)统一汇合，未齐不送选。

| 负责人 | 独占目录、依赖与交付 |
| --- | --- |
| `monster_skill_fx` | `../art/production-v1/monster-skill-fx-v01/`。一组独做首章三怪五招；依据 E1 盔角修订、E2 双石、E3 两阶段、F3 预警设计原创分层特效、技能机制和应对，交可切换的回放、打断与撞墙验证。 |
| `m4_sound_win64` | `m4/sound-win64/`。已补[声音副本交付](m4/sound-integration/progress.md)，从冻结的 `run-hdz4rz50/Project` 另建 Win64 私有副本，验三首音乐、44 短音、设置及静音，隔离存档且不含 GM；不作 M4-D。 |
| `skill_gate_record`、`skill_cost_adapter` | 剑技 `sword-soul-skill-preview/{progress,gate}.md` 和 `cost-adapter/` 均已交。30 组及 22 支援、114 段、47 判定与 100 旁路已对齐；消耗接口可注入，正式数值未绑定。 |
| `skill_ref_bindings`、`skill_space_probe`、`skill_input_branches` | 剑技 `preview-bindings/` 实测 85 个声画引用及错名；`spatial-preview/` 核 13 位移、2 投射、截墙与近远分区；`input-branches/` 补输入前置、空地、架势、抓取等适用分支回放。仅隔离验证。 |
| `skill_cue_fix` | [资源核对](sword-soul-skill-options-20261225/preview-bindings/progress.md)和[空间样机](sword-soul-skill-options-20261225/spatial-preview/progress.md)已交。独占剑技 `cue-fix/` 与 `tmp/sword-cue-fix/`，按技能、段、事件、类型、引用精确绑定，修 60 条依赖同刻判定及 15 条仅认关键词，补共享、条件、取消与去重回放。 |

后续：先等 `cue-fix`、`input-branches`，再统一核对同版数据、五处动作与位移偏差和回放，满足 §9.4 再开选稿。M4-D/M5-B 仍等验收。主会话只做调度、记录、跟进与归档，正在运行的会话和独立选稿不归档，写入占用的终态会话按本机 `closed-retry.json` 保留重试。

## 22:48 上海 · e31d5947be 已复核回执，追加三单、续两单

已交：[M5-A 创角至关房](m5/lobby-join/progress.md)两种宽度各 36 项通过，仅内存；[声音路由](m4/sfx-routing-fix/progress.md)七项修正、[设置](v1/settings-preview/progress.md)9 组、[3 首音乐](m4/bgm-demo/progress.md)和[44 个音效](m4/sfx-demo/progress.md)已就绪。[GM 预览](m4/gm-window/progress.md)、[开发接线](m4/gm-campaign/progress.md)、[同版剔除](m4/gm-release-check/progress.md)已交。以下各组独占 `.agents/plans/` 对应包及 `.agents/tmp/` 同名私有目录（M4 加 `m4-` 前缀）。可复制提示词沿用下节，唯一例外是 `gm_dev_build` 在专属临时副本开启 Unity。

- `gm_dev_build` → `m4/gm-build`：已按冻结版过 8 条件校验，只构建独立 Development Player。实产 DLL 由 `gm_release_check` 核查后才启动；不混入普通试玩或发布包。
- `m4_sound_integration` → `m4/sound-integration`：独占 20:15:34 新副本，接设置、路由和 47 个 WAV，离线编译、切场、静音、改键及保存回退；不收试听混播。待交后再定单一构建，不声称实机听感。
- `skill_event_bridge` → 剑技 `event-bridge`、`tmp/sword-event-bridge`：[时间轴](sword-soul-skill-options-20261225/skill-timeline-probe/progress.md) 180 轨过，47 个判定，旁路 100 个事件需分发验证；不改原表。动作、特效代码已落盘，续 `sword_soul_skill_preview` 原组联验和修正陈旧进度；续 `review_hub_update` 更新已交入口。前者是内部联验，不进选稿。后者不写用户回执。

旧主线程已通过 `read_thread` 回读。归档只对终态后代经 Codex `thread/archive` 执行，拒绝占用时后续再试。保留主协调、运行中、待续原组和独立选稿聊天。

## 22:41 上海 · 038e858f93 已回执，七单含一次只读巡检

[计划书 §9](../../docs/版本详细计划书-v1.md) 已更新。每 10 分钟按实际会话、各包交付和[选稿回执](selections/README.md)去重；下文 20:35 为历史状态。城镇、H11、I1 v02 六件当前通过，I1 [仅单姿试换](../tmp/m4-i1-runtime-preview/index.html)，其余物品、旧南门和小拔刀正式取舍不代选。20:15:34 版保留；[20 项真人记录](m4/m4-human-acceptance/README.md)待验。M4 原候选 30 个阻断，[任务表适配](m4/quest-tables/progress.md)后仍缺 28 帧，不用占位绕过。

本轮已派（含 `dispatch_poll_038e858f93`，只读巡检已交）。可复制提示词：`D:/dnf，按 AGENTS.md 和版本计划 §9，续做下表指定一行。仅写 .agents/plans/ 对应包与 .agents/tmp/ 对应私有副本，交可复跑验证、边界与 progress.md。不转派、不代选、不改其他组/正式工程/资产/数值/时钟/玩家档/旧包，不开 Unity、不提交。` 剑技根 `sword-soul-skill-options-20261225/`。

| 唯一负责人 | 独占包 · 任务与交付 |
|---|---|
| `m5_lobby_join` | `m5/lobby-join`、`tmp/m5-lobby-join` · 创角 24 步与创房 21 项已交。用 `CharacterSelection.current()` / `character-selected` 串起创角至关闭，假传输、桌面和窄屏键鼠联验。 |
| `motion_runtime` | 剑技 `motion-runtime`、`tmp/sword-motion-runtime` · 按 30 组真实分段制作原创动作示意，导出 `SwordPreview.mount`，接替已失败旧单。 |
| `fx_runtime` | 剑技 `fx-runtime`、`tmp/sword-fx-runtime` · `SwordFX.create` 先于动作加载，按事件回放原创特效和短音，接替已失败旧单。 |
| `skill_timeline_probe` | 剑技 `skill-timeline-probe`、`tmp/skill-timeline-probe` · 用原 C# 时间轴跨 30 组验证全中、空挥、跨段和失败；列出未支持项。 |
| `sfx_routing_fix` | `m4/sfx-routing-fix`、`tmp/m4-sfx-routing-fix` · 用 bank.json 复核 24 项，修正七项 D→B，验证密集抢占及事务失败，复跑原 18 项。 |
| `review_hub_update` | `m4/review-hub-update`、对应 tmp · 独占 `review-next.html` 与 `selections/README.md`，同步 I1 回执和已交入口，不改回执。 |

已交：[两人离线样本](m5/offline-cases/progress.md)、[奖励](m5/reward-cases/progress.md)、[分发预检](v1/distribution-check/progress.md)、[护石预研](v2/shape-compat/progress.md)、[剑技清单](sword-soul-skill-options-20261225/inventory.md)。不启真实联机、正式发布或护石实装。禁止恢复被中断的递归分包。

接续条件：① GM 的 `gm_window`、`gm_campaign`、`gm_release_check` 各自独占 `m4/gm-*` 三包，开发练习内存、非开发剔除，以同一版检查为准。② `m4_original_loops`、`m4_sfx_bank`、`v1_preferences_ui` 及路由修正交齐后，唯一音频汇合组在全新副本接三首、短音、设置和切场，验静音、无设备、保存恢复；真人听感另记。③ 预览原组独占 `sword-soul-skill-preview`。动作、特效和时间轴均交后再联验全表；未过检查不送选，最终十组由用户选。④ M4-D 与 M5-A 均验收后才启 M5-B。

## 20:35 上海 · 新版已交，I1 六件在原聊天复选

[20:15:34 Win64 包](../backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip)解压 127 项复核一致，[入口](review-next.html)已交。I1 [四武器及手持](../art/production-v1/I1/rework-v02/blades/progress.md)和[两上衣](../art/production-v1/I1/rework-v02/tops/progress.md)均交付。已回读[原物品聊天](codex://threads/01a2ad01-3abd-7763-b585-be9b5074562d)第 4 轮三张复选图，不重发。仅派 `i1_rework_index` 同步 `review-next.html` 和 `selections/README.md` 的物品入口。

等待[用户回执](selections/items/progress.md)后再安排对应项。武器手持是单姿预览，不铺全动作、不接入；其余项目未自动通过。设置与音频仍仅规划。没有新交付或用户决定时不重复派单。

## 20:23 上海 · 城镇与战场提示版已交，入口由一组独占

`m4_world_join` 已交 [20:15:34 Win64 版](m4/play-world-join/progress.md)并归档。已派 `m4_join_delivery`：只读该版 Player，按 `Player.sha256` 打包 127 个运行文件，独占 `.agents/backups/m4-play-20261225-201534/` 和 `review-next.html` 的 M4 入口，复验解压及链接，交 `m4/play-join-delivery/progress.md`。前版保留。

I1 两组沿用 20:14 原单。待两组 `progress.md` 交齐、展示页释放，再安排一次改稿展示，沿用原物品聊天。不重复分派或代选。

## 20:14 上海 · 物品六件改稿已派，音频三份方案已交

[物品回执](selections/items/progress.md)有修改意见，无通过项。以下两组独占 `.agents/art/production-v1/I1/rework-v02/` 下各自子目录，保持 I1 原 ID、24² 透明图和原框，交源稿、原大及放大新旧对照、验证及 `progress.md`：

- `i1_blades_v02` → `blades/`：重画原四把武器，可采用太刀、刃身略长，按装备 ID 对照同一剑士待机单帧手持效果。先复选，不铺全动作。
- `i1_tops_v02` → `tops/`：重画山行短衣和灰铸胸甲，突出肩领、层次和材质区别。

两组交齐再安排一次展示，沿用[原物品聊天](codex://threads/01a2ad01-3abd-7763-b585-be9b5074562d)，同步更新索引，不改用户回执。鞋靴、饰品、材料、空槽、品质框仍待定，不扩图或实装。

[设置](m4/play-settings/contract.md)、[音乐](m4/play-bgm/scenes.md)、[音效](m4/play-sfx/events.md)三组已交规划并归档，未派制作。`m4_world_join` 仍独占汇合工程，等实际交付再派打包与入口，展示页不得同时交给两组。

## 20:06 上海 · 七包已交，汇合与音频规划并行

19:47 七组已交并归档。以下四组已派，查各自 `progress.md` 和实际会话，不复派：

| 会话 | 独占包及任务 |
|---|---|
| `m4_world_join` | `play-world-join`，按下方 19:47 的顺序从 19:42:55 副本合七包，复跑九组及城镇、章节、试炼，唯一 Win64 构建者。交齐后再派单一 ZIP 和入口组。 |
| `m4_audio_contract` | `play-settings`，共用菜单、分轨及静音接口、预览撤销、改键、显示与独立存储约定，给音频两组。 |
| `m4_sfx_plan` | `play-sfx`，核对已有 8 个战斗短音，补齐格挡、破招、试炼、城镇和工坊事件清单、优先级、去重及失败用例。 |
| `m4_bgm_plan` | `play-bgm`，暮铃镇、普通战斗、首领/试炼三类原创音乐方向，循环与转场状态表、试听步骤。 |

音频三组按[版本计划 §9.2](../../docs/版本详细计划书-v1.md)只交规划文档，暂未制作新声音或接入。选稿与正式工程边界沿用下文。

## 19:48 上海 · 计划和试玩包已交

[版本计划 §6.5、§9](../../docs/版本详细计划书-v1.md)、[19:42:55 ZIP](../backups/m4-play-20261225-194255/M4-play-20261225-194255-win64.zip)、[入口](review-next.html)已交，126 项解压校验通过，页面已释放。下表七单仍按各包完成状态接续，部分已交，不重派。音效、音乐、设置菜单目前只入计划。

## 19:47 上海 · 巡检每 10 分钟，版本计划和下一批

用户更新巡检周期为 **10 分钟**。`version_plan_update` 负责[版本详细计划](../../docs/版本详细计划书-v1.md)，新增音效、原创音乐、设置菜单三项为排期，未派制作。`town_stroll`、`town_stroll_delivery` 已交并归档。首批装备和材料图标只在[独立选稿聊天](codex://threads/01a2ad01-3abd-7763-b585-be9b5074562d)等用户决定，未确认勿扩图；其他约束同 19:20。

`m4_next_build` 已交 [19:42:55 六包版](m4/play-build-next/progress.md) 并归档。九组离线回归及启动通过，未验收真人全程和听感。`m4_world_delivery` 已派：`只读该版 Player，在 .agents/backups/m4-play-20261225-194255/ 打 ZIP 复验解压，更新 review-next.html 的 M4 入口及该页与 selections/README.md 的 I1 选稿链接，不改回执。`

**以下七组已派，勿重复派单**。可复制提示：`D:/dnf，读 AGENTS、版本计划 §6/9、本行和相关 progress.md。独占 .agents/plans/m4/<包名>/ 与 .agents/tmp/m4-<包名>/。只读既有游戏代码和素材，私有测试，交 apply.py install(scripts)、独立 C#、离线编译与真实回放或轨迹对照、接线说明、限制和 progress.md。保留旧包与正式工程，不动数值、时钟、玩家档、回执和其他组；不开 Unity、不提交、不转派。`

| 会话 | 包名 → 独立任务 |
|---|---|
| m4_town_nav | `play-town-nav → nav-v02 双态脚点、九站、整数镜头，Move/Nearby/Lens。` |
| m4_town_hero | `play-town-hero → motion-link-v01 与 outfit-motion-v01，296 姿四套，TownMotion.Advance/Look 接 Move。` |
| m4_town_actions | `play-town-actions → 六包版 Campaign 九站逻辑、确认与存档、菜单步行隔离、真实灯景。` |
| m4_mine_cues | `play-mine-cues → 二章盾面、连线与后排优先。` |
| m4_rift_cues | `play-rift-cues → 三章干岸、扣蓝环裁切与破招。` |
| m4_court_cues | `play-court-cues → 四章真假镜、封墙缺口和弧斩。` |
| m4_trial_cues | `play-trial-cues → 单人试炼印记、脉冲、换位与失败反馈；保留 F/G/H 关闭。` |

合流：全交后只派一组独占 `play-world-join/` 和 `.agents/tmp/m4-play-world-join/`，从 19:42:55 版复制新私有工程，核对七组守卫与文件清单，统一串联输入/镜头/设施及八张图、战斗提示和 HUD，先回归再单一构建。章节提示先 Draw，再按 ReplacesWarning 过滤原圈；试炼不改结算。不要照抄浏览器 M/Q/E 键。下方为此前状态。

## 19:37 上海 · 巡检改为每 5 分钟，四项补丁已齐

`m4_lantern_return`、`m4_craft_guide`、`town_nav` 已交并归档。`town_stroll` 已交可展示的[独立试玩](../art/maps/dusk-town-rework-v1/production-a/stroll-v02/index.html)，报告由原组收尾。以下两单已派，查实时状态去重。选稿仍在独立聊天，未定项沿用 19:20 约束。

- `m4_next_build`：`D:/dnf，独占 .agents/plans/m4/play-build-next/ 与 .agents/tmp/m4-play-build-next/。按 play-build/progress.md 末三条从 17:36 快照新建副本，依次各装一次 play-routes → play-practice → play-rescue → play-journal → play-gear → play-craft；验证原四组和新增四项，单一负责人构建 Win64 并烟测，交说明、哈希和 progress.md。保留所有旧包与路径防护，不改正式工程、玩家档或规则。` 交付且页面释放后再派一组打新版 ZIP 和更新入口。
- `town_stroll_delivery`：`D:/dnf，独占 .agents/plans/review-next.html 与 .agents/plans/selections/README.md 的城镇、剑士试玩入口和操作说明，核对链接。stroll-v02 是独立离线页面，保留 M4、原稿和选稿回执。` 两组均不转派、不提交。

## 19:32 上海 · 试玩入口已更新，继续下方原单

`m4_build_delivery`、`m4_slot_compare` 和 `m4_quest_log` 已交并归档。19:23 版 [试玩 ZIP](../backups/m4-play-20261225-192344/M4-play-20261225-192344-win64.zip) 的 126 项已核验，[入口](review-next.html)已更新，页面已释放。装备和手记是下一版候选，等 `play-rescue` 与 `play-craft` 收尾再按 19:26 顺序合包。城镇独立试玩等 `town_stroll` 实物验收完成再安排展示。

## 19:30 上海 · 旧试玩入口收尾，继续下方两批原单

`town_layers`、`hero_motion_link`、`hero_outfit` 和 `m4_play_build` 已交并归档。城镇分层、296 姿与四套换装已给 `town_stroll`。`town_nav` 和 `town_stroll` 原位收尾，待交后再更新城镇入口。M4 19:23 包启动通过，启动环境无音频设备，尚未验听感。下节四项仍在各自组，未齐前不开下一版构建，候选脚本不等于验收完成。

仅新增 `m4_build_delivery`：`D:/dnf，只读 m4-play-build/Player/ 必要运行文件与说明，排除用户档和日志，独占 .agents/backups/m4-play-20261225-192344/ 做离线 ZIP、校验清单与哈希；只更新 .agents/plans/review-next.html 的 M4 入口和相关旧描述并核对链接，不动其他包、城镇、选稿或正式工程，不外发、不提交。` 此组交回页面后方可再安排页面更新。

## 19:26 上海 · 继续上一节城镇与动作，M4 新增四项已派

19:20 表仍有效。`m4_c1_routes`、`m4_practice_join`、`m4_parry_inputs`、`approved_index` 已交并归档。其余在原会话接续，无需重派。`m4_play_build` 报告新 [Windows 试玩](../tmp/m4-play-build/Player/Campaign.exe) 已通过启动检查，独立新档，首章修桥/修钟、练习已入包；保护该目录。以下四项还不在此版。

可复制提示词：`D:/dnf，按本节对应一行续做。以 unity-join + play-routes + play-practice 的副本为基线，交 apply.py 的 install(path)，沿用 play-routes 私有路径守卫，支持私有 Adventure .cs/.cs.in，补齐离线编译、真实控制或服务验证、progress.md。独占 .agents/plans/m4/<包名>/ 与 .agents/tmp/m4-<包名>/。不动原包、其他组、正式工程、玩家档、规则和数值，不开 Unity、不提交或转派。`

| 已派会话 | 包名 → 可复制任务 |
|---|---|
| m4_lantern_return | `play-rescue → 首章漏救后回访 04，保持路线与敲钟条件、真实撞墙触发、首胜唯一与当前主线；处理菜单溢出，告知手记组。` |
| m4_quest_log | `play-journal → tab 4，镇内四章手记，按真实发现、交付和勘察进度显示下一步和支线传闻，不提前揭示隐藏条件。` |
| m4_slot_compare | `play-gear → tab 1，12 槽分组、同槽比较、预设和换装，预览不写档。` |
| m4_craft_guide | `play-craft → tab 2，工坊缺料和可获得来源、同名装备选择和升阶确认；与装备组统一实例编号。` |

汇合顺序：救援 → 手记 → 装备 → 工坊；四项交齐后交单一构建负责人在**新目录**合包和回归，勿覆盖 17:36 或本轮包。城镇试玩独立，等交付后由展示组同步入口。选稿只在原独立聊天；无新决策不越过待选项。

## 19:20 上海 · 多屏城镇 v02 与 H11 换装已通过，继续并行试玩

用户在主会话确认「城镇与换装都已经通过」。见[城镇](selections/town/progress.md)与[换装](selections/hero/progress.md)回执。策划 3.0 只调度、跟进、归档和记录；选稿沿用独立聊天。下表均已派，查实时名单和各包 progress.md，不复派。旧版南门、小拔刀 A/B 正式取舍与终局 F/G/H 未定，NPC 后置。

共用提示词：`D:/dnf，读 AGENTS.md、调度首节及相关回执，仅在下表本行独占目录续做，保留上游，交付实物、验证、限制与 progress.md，并同步下游。美术 ultra。不得改正式工程、数值、时钟、玩家档、旧包或他组文件，不代选、不转派、不提交。` 城镇根 `.agents/art/maps/dusk-town-rework-v1/production-a/`，剑士根 `.agents/art/swordsman/2026-12-25/`，M4 根 `.agents/plans/m4/`，临时包 `.agents/tmp/m4-<对应目录名>/`。

| 会话 | 上游 → 独占目录与可复制任务 |
|---|---|
| town_nav | `districts-v02 → nav-v02/，制作自由碰撞、九站交互与修复状态可达性数据。` |
| town_layers | `通过的世界图 → layers-v02/，制作 Tiled 分层与环境状态图，交给浏览组。` |
| hero_motion_link | `通过的单手动作 → motion-link-v01/，制作站走跑衔接、起停与转身候选。` |
| hero_outfit | `H11 和 motion-v06 → outfit-motion-v01/，将换装延伸至新版走跑透明帧。` |
| town_stroll | `汇合上述数据 → stroll-v02/，交离线自由行走、跟随视窗、九站交互和换装浏览；区分预览与真实玩法。` |
| m4_c1_routes | `17:36 试玩 → play-routes/，首章标准、修桥与修钟敲钟手操分支，交 apply.py。` |
| m4_practice_join | `同版 → play-practice/，C3-04 前可选练习旋风和精挡反击，不发奖励，交 apply.py。` |
| m4_parry_inputs | `同版 → play-parry/，验证实际输入链、精挡反击命中、改键与失败路径。` 已交，9 例通过，已归档。 |
| m4_play_build | `两份 apply.py 的 install(path) 只应用到新副本，复跑含招架的控制回归 → play-build/，独占 Unity 构建至 .agents/tmp/m4-play-build/Player/Campaign.exe。` |
| approved_index | `仅同步 review-next.html、selections/README.md 的用户决定并检查引用。` 已交，100 处通过。 |

汇合：旧 `unity-join/`、`m4-join-review/` 与 `m4-unity-join/` 只读。新城镇与 M4 各自验收后再由展示组更新入口，不提前宣称就绪；出现新选稿才送原聊天。主会话逐项归档。下文均为历史。

## 19:10 上海 · 多屏 v02 已在原城镇聊天展示，等用户决定（历史）

`town_districts`、`town_camera` 交付同一装饰版 `87c6f6bdc1cf`。收尾单 `town_delivery` 已完成：`只更新 review-next.html 与 selections/README.md 的全景、离线浏览、动图和九站入口，检查链接；不改上游或回执，不代选。` 原城镇聊天第 5 轮已读回全部四项，不重复送审。19:10 核对 205 个会话，193 子会话、8 旧主会话已归档，仅保留 1 个协调主会话和 3 个选稿聊天；在制 0。

下一步只按[选稿索引](selections/README.md)对应聊天的实际新意见调度。多屏布局、旧版南门提示和换装仍待定。剑士 B1 和本轮展示动作已通过，四招仅视觉通过。尚未授权正式接入、改时钟或数值，终局 F/G/H 未定，NPC 后置。无新反馈则不派单。下文为历史。

## 18:42 上海 · 扩镇续作，剑士回执已到（历史）

策划 3.0 只调度、跟进、归档和记录。旧批次 `review_delivery` 已归档。已核对[剑士回执](selections/hero/progress.md)及原聊天：B1 鬓角和本轮展示的动作稿通过；不替用户指定小拔刀 A/B 正式版，换装待定。四招只通过视觉样片。[城镇反馈](selections/town/progress.md)要求多屏，原两张单幅候选均未获选。已有两个制作会话中断后原位恢复，勿重派。

共用提示词：`D:/dnf，读 AGENTS.md 和三份选稿回执，只做下表指定一行。复用原稿，仅写独占范围，报告实际交付与限制；不动上游、回执、正式工程、用户档，不代选、转派、联网或提交。地图根为 .agents/art/maps/dusk-town-rework-v1/production-a/。`

| 负责人 | 依赖 → 独占范围及可复制任务 |
|---|---|
| town_districts | `A 和扩镇意见 → districts-v02/，续制多屏街区、拉开建筑、增加点缀，保持原生比例，交 world.png、sites.json、检查和 progress.md；同步镜头组。` |
| town_camera | `并行做跟随浏览，等街区实图与脚点再联验 → camera-v02/，交离线浏览页、站点、路线预览、边界检查和 progress.md。` |
| selection_sync | `按本轮剑士通过和城镇返修意见，仅同步 .agents/plans/review-next.html、.agents/plans/selections/README.md，查链接与锚点，不等新图。` |

收尾：主会话跟进归档。多屏实物及浏览验证齐后交展示组更新入口，再由原城镇独立聊天展示，等待用户选稿。未开放正式接入、终局 F/G/H 或 NPC。下文均为历史。

## 18:35 上海 · 制作交付，等待选稿（历史）

用户再次明确策划 3.0 只做调度、跟进和归档；参考查询、制作、页面、验证交其他会话。独立选稿聊天展示、接收决定，不代选。`single_walk`、`single_run`、`charge_draw`（含用户追加的剑魂拔刀节奏研究后 B 版和大拔刀）、`town_open` 和城镇聊天的 `inspect_town_source` 已归档。剑士看 `motion-v06/`，城镇两种空间看 `production-a/roomier-v01/` 和 `production-a/iterations/roomier-v1/`。原剑士与城镇聊天已各派送一次，勿重复。唯一收尾 `review_delivery`：`根据已交稿维护 review-next.html、selections/README.md，旧稿明确区分，不改上游、工程、用户档和回执，不代选。` 原先已通过的是四招特效样片，非新动作。除用户新反馈外无空缺可补派。下文全部为历史。

## 18:21 上海 · 剑士三项、城镇一项返修已派（历史）

18:17 归档清单 `verified-181745.json`，旧子会话 183、旧主会话 8 已归档，保留一个协调主会话与三个选稿入口。依据[剑士反馈](selections/hero/progress.md)及聊天原话开以下三项。独立选稿聊天只由用户选稿；制作组完成后由主会话汇总原速样片、送原剑士聊天、归档。按实时名单、原目录和用户最新回执续做。无新任务不填空位。

共用提示词：`D:/dnf，美术 ultra；读 AGENTS.md、selections/hero/progress.md；按表单行只在 .agents/art/swordsman/2026-12-25/motion-v06/ 对应子目录制作单项动作送审样片。保留旧稿，B1 仅作比例参考，交 real.gif、keys.png、透明帧或引用、时钟、脚本和 progress.md；不代选、不转派、不改上游/正式项目/用户档、不联网或提交。`

| 负责人 | 上游 → 独占目录与可复制任务 |
|---|---|
| single_walk | `H1、H4 → walk/，参考站立，改为右手单手斜垂持剑慢走，另一臂自然摆动。` |
| single_run | `H4、B1-recovery → run/，单手带剑跑步，前倾、蹬伸和腾空，动作与慢走区分。` |
| charge_draw | `H7、v05 → draw/，准备后蓄劲再快速挥出，保留双握、平刃和右腰收势；列明相对原版时钟。` |

[城镇反馈](selections/town/progress.md)从原选稿聊天读回。该轮中断前 `inspect_town_source` 仅查资料，无交付冲突。独立并行 `town_open`：`沿用 A，读 assembly、terrain 及各分层，仅写 .agents/art/maps/dusk-town-rework-v1/production-a/roomier-v01/，保持建筑像素比例，拉开街区并点缀边缘；交 town.png、town-2x.png、脚本及 progress.md，暂不接入。` 主会话送原城镇聊天。

[四招特效样片](selections/fx/progress.md)均获通过，仅视觉样片。B1 鬓角、换装、A 组装与南门未决。未授权正式接入或数值变更；终局 F/G/H 仍待定，NPC 后置。下文均为历史。

## 18:14 上海 · 选稿在项目独立聊天中处理（历史）

「策划3.0」是唯一协调主会话。已归档 183 个子会话、8 个旧主会话；另保留用户直接处理的 3 条独立选稿聊天。195 条逐条回读，清单在本机 `.agents/tmp/session-archive-1225/verified-181403.json`。已完成 `six_index` 和 `hud_copy`，送审入口 [review-next.html](review-next.html)，三处文案修补只通过离线应用检查，未实拍。下方派单全部为历史，不复派。

待选稿见 [选稿索引](selections/README.md)。回复由相应聊天记录在 `selections/<主题>/progress.md`，巡检已跟踪。新信号先查回执，必要时 `thread/read` 读取对应用户原话。候选展示、示例回复、沉默或只通过其中一项均不授权其余部分。选稿不使用子智能体；同主题后续直接在原选稿聊天继续。正式工程接入与数值改动另行决定；终局 F/G/H 仍待定，NPC 后置。无新决策或独立空缺时勿重复开工。

## 18:06 上海 · 归档完成，按空位续做（历史）

项目只保留「策划3.0」主会话。18:05 已通过 Codex 逐条读回 190 条项目会话：8 个旧主会话、181 个子会话归档，保留本会话，余 0。旧批次 10 组已关闭；视频组第 5、6 集记录已落盘，只缺六集对照。上次 46 项占用已解除；汇总依据在本机 `.agents/tmp/session-archive-1225/verified-180552.json`。不要因旧记录再派相同任务。

下一批仅两项可并行，均由主会话汇入 `review-next.html`，完成后归档。共用提示词：`在 D:/dnf 只做下表指定一行；保持上游只读，不改正式工程、玩家档、其他候选或调度记录，不转派、不联网、不启动 Unity、不提交。交文件、简要记录和限制。`

| 负责人 | 依赖 → 独占写入范围；可复制任务 |
|---|---|
| six_index | `依据 M4/video-review-6/01.md 至 06.md 及旧调研，整理六集对照、画面和口述区别及本作取舍；只新增同包 comparison.md 并在 progress.md 追加状态。不重复解码。` |
| hud_copy | `依据 A/hud-review 发现的三处孤行，基于 hud-visible 生成隔离文案补丁和可复跑的应用检查，明确未实拍边界；只写 A/hud-copy/，不改上游。` |

主会话负责验收入口、归档与交接。B1、正式地图、数值方案仍待用户审定，终局 F/G/H 不开放，NPC 后置。下文全部为历史。

## 17:33 上海 · 策划接续（历史）

先归档、后推进，主会话只负责分配、接口、验收和记录；用户要求少回复。163 个既有子会话已建本地清单，117 个已由 Codex 归档，46 个返回 active writer，依靠原有三分钟任务限定在该名单内补归档。两条主线程保留。项目快照 `.agents/backups/dispatch-20261225-172730/project.zip` 已核回读。新任务按实际在跑名单去重。

可复制提示词：`D:/dnf，读 AGENTS 和本节，按下表单行职责续做。只写该行独占目录，复用已有候选并保留上游，交可重跑验证、实物和 progress.md，写明限制并通知主会话；美术 ultra。正式工程、场景、配置、用户档和其他包只读；不转派、联网或提交。` 下面各项可并行，按包取代同名历史安排。

| 任务 | 输入 → 独占目录与交付 |
|---|---|
| hero_review | 剑士 B1-recovery/H9 与 F1/v02 → 剑士 `B1-f1-review/`，五件、双握和刀光遮挡联验，送审动图。已交。 |
| h11_fit | H4/H7 清稿 → 剑士 `H11/`，宽袖、宽刃换件与城镇 0.44 / 战斗 1× 送审。 |
| town_hud | A 的 hud-visible 实拍 → 同级 `hud-review/`，双分辨率中文、南门切换及遮挡。 |
| vfx_close | F5–F8 和技能时钟 → production-v1 下 `fx-four-review/`，修尺寸回读，复验累积顿帧和分层，不替换旧图集。 |
| reward_timing | F4/ui-sync → 同级 `room-timing/`，850 ms 切房与结算边界。 |
| growth_choice / wood_test | M4 数值联审 → M4 `growth-choice/`、`shortcut-upgrade/`，分别实测 51–60 空段和捷径强化。 |
| unity_close | profile-join、battle-join 及先前手操包 → M4 `unity-join/` 新版和 `.agents/tmp/m4-join-review/`，保留旧播放器，补章节装配、输入和读写测试。 |
| video_close | 本地六集 → M4 `video-review-6/` 追加 P5/P6 及对照，参考图不入库。 |

剑士根 `.agents/art/swordsman/2026-12-25/`，A 根 `.agents/art/maps/dusk-town-rework-v1/production-a/`，M4 根 `.agents/plans/m4/`。主会话将已交内容汇入验收页和交接；B1、正式地图与数值须经过评审，终局槽仍待定。不要依据本表自动重派。

主会话只负责派单、接口协调和验收。当前运行时共 41 个并发槽（主会话 1 ＋子会话最多 40），以运行时和实时 running 数为准，已完成的会话不占运行槽。每轮交叉检查在跑名单、目录和 progress.md，优先续原负责人，失败中断且确认原负责人退出后再交接。美术用 ultra，独占写入各包，先交可用接口，完成写进度并通知主会话。其他包、用户档、正式 Assets/Config/Tools 和场景只读。未经授权不提交、推送、安装、付费、联机或发布。NPC 后置。

## 恢复分工 · 2026-12-25 16:26:23（覆盖下表同包旧负责人）

可复制提示词：D:/dnf，按 AGENTS.md 只在下列负责目录续做缺件，复用已有原创候选，给出可复跑验证、预览和 progress.md；正式工程、其它包及玩家档只读，不提交、不联网、不转派。负责人并非实时运行数。

- hero_h10_clean → 剑士目录 B1-recovery/，先 H4/H7，再 H9 317/343/369 ms 透明缺口及其余动作；不改原 clean-b。修补后须检查 F1 遮挡，H11 等行走与横斩。
- f1_checkfix → F1/v02（实际交付路径取代 side-b1）、F3/sync-v03、F4/ui-sync，核前后层、预警撤销与奖励成败；f2_resume → F2/scene-b1 已交。fx_four_recovery → fx-four-recovery、F5-whirlwind、F6-parry、F7-skyfall、F8-edge-storm，按真实事件核透明层、时序和预览。
- hud_resume → A 的 hud-visible/，六集复看仅 six_video_review。matchups_log → M4 balance-review/ 与 balance-economy 文档，核重试预算和同路线联跑。其余数值已分包交付。上游变更再联验；结果和限制见 WORK.md。

## 当前批次：B1 动作、数值与特效（覆盖以下旧批次）

用户已选 H7/v02/B（1.81 头身、短竖眼），只修耳前鬓角。`hero_h7_qfinish` 已交 `H7/v02/B1/`，收短 6 px，差异限局部 101 px，表情、Alpha 与锚点一致。动态近 90°，静止保留斜侧；v05 动作已通过，勿重摆或重复选图。所有美术只用原创图、ultra 独立上下文；特效与五件角色分离。用户已追加数值规划与特效并行。40 是子会话上限，服务可能提前限流；查实时 running/errored 和独占目录，遇 502 或限流仅按实际情况续原负责人，勿为凑数重复开。

可复制共用提示词：`D:/dnf，按 AGENTS.md、docs/美术并行排期与提示词-v1.md 或 docs/版本详细计划书-v1.md §6 执行下表对应职责。只写指定新包，复用已交上游；交可重建产物、验证结果和实际限制，写 progress.md 读回并通知主会话。禁止改正式工程、用户档或其它包；不安装、付费、提交、转派。` 下列都是已派任务，表不代表实时运行数。

| 负责人 | 独占范围及汇合条件 |
|---|---|
| `hero_h4_clean` 至 `hero_h10_clean` | `.agents/art/swordsman/2026-12-25/` 下依次 `walk-depth-v3`、`jump-v3`、`hit-v3`、`H7`、`H8`、`H9`、`H10` 各自的 `clean-b/`。以 H7/v02/B1/pixel/Head.png、Expression.png 为准，五件、原速慢放和锚点复验。H11 等 H4/H7 可用清稿后做换件与城镇比例。 |
| `town_hud_visible` | `.agents/art/maps/dusk-town-rework-v1/production-a/hud-visible/`，U4.1 与 A 实际 IMGUI 叠层、字体和南门复验；仅独立 Unity 副本。 |
| `e1_helm_edge`、`e2_stones_overlap`、`hero_feet_anchor`、`combat_wall_step` | `.agents/art/production-v1/` 下 `E1/edge-v02`、`E2/overlap-v02`、`scene-trial/feet-v02`（已交），与 `.agents/plans/m4/wall-step/`。各自修盔角、双石同靶遮挡、靴底、左右撞墙，不用放宽判定迁就图像。 |
| `art_f1_blade`、`fx_hit_scene`、`fx_warning_sync`、`art_f4_rewards` | `.agents/art/production-v1/` 下 `F1/side-b1` 刀光与盾光、`F2/scene-b1` 事件与实景、`F3/sync-v03` 真实五招预警、`F4/ui-sync` 结算反馈。对齐动作和事件，缺实帧须明示。 |
| `fx_whirlwind`、`fx_parry`、`fx_skyfall`、`fx_edge_storm` | 同根 `F5-whirlwind/`、`F6-parry/`、`F7-skyfall/`、`F8-edge-storm/`。据 M4 data-bridge + skill-runtime 做旋风、招架、天落、刃风独立透明特效样片，B1 只作尺度参照。 |
| `balance_growth`、`balance_economy`、`balance_skills`、`balance_encounters`、`balance_trial`、`m4_build_matchups` | `.agents/plans/m4/` 下 `balance-growth`、`balance-economy`、`balance-skills`、`balance-encounters`、`balance-trial`、`build-matchups`。分测 1–90 解锁节奏、材料与强化、八招资源、16 房容错、终局窗口、三构筑同场差异。可调数值表、隔离敏感性和实测依据；不直接改正式表。交齐再合并冲突与联跑。 |
| `m4_dev_console`、`m4_unity_join`、`six_video_review` | M4 下 `dev-chapters/` 开发版真实节点、`unity-join/` 隔离手操入口、`video-review-6/` 六分 P 唯一复看组，按已落盘分集接续。 |

已交：H4 旧 A 单姿、H7 B1、U2–U5、I1/I2、F1–F4 初版、scene-trial、T2-delta；M4 的 profile-join → battle-join → trial-gate → journey 已三构筑固定回放通关。`ending-record` 六份旅程档、`manual-route` 手操短段到 Lv15 及 Lv90 试炼交接、`reward-controls` 失败重试、`mine-balance` 1368 场已交。不能据此宣称真人通关、构筑不可替代或正式接入；终局 F/G/H 仍待审，28 处缺帧不补假图，L1 仍等表冻结，NPC 后置。

## 前一批次（状态以当前批次与 progress.md 为准）

可复制派单前缀：`D:\dnf，按 docs/美术并行排期与提示词-v1.md 对应包或 docs/版本详细计划书-v1.md §6 执行下表任务。仅写指定候选目录，别改上游、共享工程与用户档。复用已交输入，给可重建产物、验证命令、实际结果、缺口；写本包 progress.md 并通知主会话。不自行提交、付费或分派。` 表内是已下发的任务，不能看到空位就重复启动。

- 主角根 `.agents/art/swordsman/2026-12-25/`。母版 model/v03；普攻用 horizontal-draw-v2/action/v05（4a1d9c55），不再用 v04。刀平、小跨、左侧双握向后起、249 ms 过目标、520 ms 右腰 +100°。521 姿指定异常交叉/脱柄为 0。`sword_review_v3` 抽测 17 姿后退出，`h3_review_close` 接管 draw-review-v3/v05 审图归档。H4 纵深、H5、H6 已交，H8 看 v02 前导、H9/H10 看预演。H7 只有 315 ms 一帧，v05 与原底 28 点相同。
- **用户已通过 v05 动作，像素稿退修**。H3 归档已交。待机保留原斜侧，移动、施技在画面中接近 90° 侧身。更 Q：饱满大头、圆脸颊、极简短鼻、短下巴、近侧大眼、短身，肘膝清楚，衣甲色块利落。不能改已通过的动作，也不能照搬参考。`hero_h7_single` 独占 H7/v02/ 重画一张 315 ms；`walk_depth_v3` 独占 walk-depth-v3/profile-study/ 用同侧脸对照一张支撑姿势；不另造角色。**像素获选后** H7 主攻 520 ms 空挥/命中，H4 走、H5 跳、H6 受击、H8 追斩、H9 破势、H10 回风守按原分工并行，新增版本子目录保护旧稿；H11 等 H4/H7 清稿。独立特效不能写入人物帧。
- `six_video_review` 为用户指定的唯一六集重看负责人，ultra，独占 `.agents/plans/m4/video-review-6/`。按 BV1nh411b7yC P1–6 与 `.agents/tmp/pixel-warriors-video/` 本地六片核对内嵌字幕和实机，逐集按时间码记真实覆盖、Q 版观察、玩法和旧调研错漏，Q 版依据先发 H4/H7；不转派、不抽取素材做成品。
- 暮铃镇 A 铃庭环街已选。`production-a/` 八来源、assembly、hud-trial、unity-trial 均已交。九点两态和 Tiled 复导、Unity 副本、构建烟测通过。相机图不含 IMGUI，字体与实际叠层待验。禁止重复选 A/B、覆盖工程。场景 S1–S3、敌人 E1–E3、F2/F3、U1.1、T1/T2 均已出候选。

| 负责人 → 独占包 | 已解锁任务与下游 |
|---|---|
| art_u2_battle / art_u3_gear / art_u4_town / art_u5_keys → `.agents/art/production-v1/` 各 U2/U3/U4/U5 | 按 U1.1 做战斗、当前四槽背包、九点城镇、改键实排。U3/U4 用 U1 选中箭头；U4 复用南门避让。 |
| art_i1_items / art_i2_status → I1/I2；art_f4_rewards → F4 | 15 物品及空槽/品质框、技能状态资源图例；I1 已发图，F4 做奖励/制作/强化反馈，失败不闪成功。 |
| art_f1_blade → F1；art_scene_trial → scene-trial | 只用已交 H7–10 锚点做独立前后层特效。场景组在独立副本试摆 S1/S2＋E1–3＋F3，核双怪、预警与贴墙。 |
| art_t2_delta → T2-delta；art_f3_warning → F3/v02 | 核验新交候选跨包 ID/锚点；S1 三张预览变过，由原 F3 负责人以新图重新合成和复核后交回 T2。 |
| combat_input_fix → `.agents/plans/m4/combat-input`；combat_enemy_turns → enemy-turns | 末敌死亡后按 X 可自然清场、两处追斩先查配置蓝量；首领序号和预警恰好一次。合入 battle-join 一次。 |
| combat_view_bounds → warning-view；training_flash_fix → training-flash；m4_reward_controls → reward-controls | 预警显示按真实锁定与截墙，木桩清场伤害字，M2/M3 受阻结算按钮与键盘重练。互不改规则与美术包。 |
| m4_quest_tables → quest-tables；m4_c1_grants → c1-grants | 以已有任务权益和节点生成真实 Quest/Reward 候选再跑严格校验；C1 新首胜与抽选替换夹具，捷径不送物品。 |
| m4_profile_join → profile-join | 独占统一档案半边，包括旧 floor 补差。合 data-bridge、slot-adapter、save-v3、skill-unlock/loadout、settlement、regional-claims、c1-grants 和 workshop。只留一处 ProfileStorage、ValidateProgress 和实例容量判断。 |
| m4_battle_join → battle-join | 合 c1-room、combat-c2/c3/c4 真实敌人和路线、skill-combined、输入与敌人修订，重试事件只清一次。 |
| m4_trial_gate → trial-gate；m4_journey → journey | Lv90＋clear:C4-04＋c4_c04_boss＋c4_q05_close，真实装备入单人试炼。试炼仅原按键、F/G/H 待审，胜利仅内存信号。总入口按 profile-join → battle-join → trial-gate 顺序安装，三构筑新档实战固定种子复放。先做接口再接真实上游，未验段须标出。 |

M4 现有基础包、四章独立战斗、结算、路线、v3、技能组合、工坊、调试面板和回放均已有候选，勿重派。regional-claims 的 64 路 768 战用首章替身；真实整局看 journey 的最新版及输入指纹。首轮三构筑已发出内存胜利信号，仍待复验，不能宣称结局存档或流派不可替代。quest-tables 已补两表，适配后 28 个同名动作帧缺口不得用占位绕过；L1 等章节与战斗表冻结。分包通过不等于正式工程接入。

## 历史派单及验收口径（仅作参考）

首轮任务：sword_model_final → horizontal-draw-v2/model，sword_action_horizontal → horizontal-draw-v2/action，walk_cycle_v3 → walk-v3，map_visual_concepts → concepts-v2，map_tiled_art_pass → tiled-scaffold，town_pixel_detail → workshop-study；M4 的 m4_cross_validation → review、m4_chapter_rewards → chapter-encounters、m4_reward_claim → claim、m4_level_cap → level-cap、m4_content_node → content-node。复核先完成，已由 H4 补位。以进度文件为准，不能只看此表判断是否在跑。

## 可复制的后续任务（按空位、依赖并行）

- 最新返修为硬条件：首帧左侧双握、剑尖向后，**宽刃面翻到近似平行地面**，刃口朝横切方向，手腕与护手一起转，不能仅调整剑尖高度或把剑换窄。抬高骨盆、减小步幅，只小跨步，膝盖微屈，禁止深蹲；249ms 交用户截图对应姿势的前后对比。右侧 +100° 收势保留。视频拆解已经交 `reference-92/observations.md`。动作组独占 `action/`，H3 只读复核，对照前述最新版，禁止把旧 GIF 当新稿。
- 已交：H4 横行样片、H5 单跳、v03 静态模型复核与视频拆解。H4 四张静图直接随连续位移有滑步，纵深和城镇仍需修正；H6 已出回放和衔接，原会话 502，中断项仅补验收记录和缺件。地表 `town_terrain_finish`、组装 `town_assembly_finish` 已接续，组装按 `production-a/assembly/README.md` 分批汇合；M4 `m4_skill_drafts` 负责 `skill-drafts/`。名单以实时协作状态为准。
- H5/H6：读取 docs/美术并行排期与提示词-v1.md、只读 v03 骨长及固定镜头约定，独立做 560ms 单跳 / 受击与回正各一项，无特效。分别只写 .agents/art/swordsman/2026-12-25/jump-v3/、hit-v3/，交姿势条、预览、采样和落地/接回验证。无须等正式像素稿；禁止另造角色。
- H3：`sword_sweep_finish` 已接手 `horizontal-draw-v2/action/`；`v03_rig_delivery` 收尾 `model/`。最新要求：首帧两手在角色自身左侧，剑尖朝后，双握全程，腰胯带动水平扫出。B 站 BV1WV4y1X7Ab 的 01:32–01:33 只参考起手与斩击；249ms 命中后继续横扫，520ms 双手低收于右腰，剑朝角色右侧 **+100°**（角色稳定正前 0°，正右 90°），俯视标角。不可只经过 100° 又回正或高举。旧右起、单手起势和正前收势均作废，`low-finish-v03.blend` 只校准双握与高度。独占同级 `draw-review-v3/`，用同一骨架、镜头和新版动作数据合成审阅稿。验握点、支撑脚与遮挡，不画特效。H4 与 H3 通过后并行 H7 单帧和 H8–H10 摆姿；用户确认关键帧前不批量清稿。
- 地图：选稿与双态锚点已完成，不再等选图。只写 `.agents/art/maps/dusk-town-rework-v1/production-a/` 下各自的包。地表 terrain/，工坊 workshop/，左街道场和告示栏 buildings/，右街仓库旅店与状态18 shops/，钟楼、南门、裂墙固定轮廓 landmarks/，常态植物与街具 props/，断桥与状态15 bridge/。按 `workshop/placement.json` 和 `assembly/assemble.py` 交件。组装组独占 assembly/，复导验证九锚点、遮挡和底图＋七状态。勿改 Unity 源图。
- 地图状态：灯位和钟室已定位。独占 `production-a/states/` 交 16/17 停摆互斥、19 南门灯、20 街灯（不叠南门）、21 救援提示（只复用已核实的项目素材或环境差分，NPC 后置，注明待替换）。核对源层，七态不重复派。地标灯 (271,295)/(365,295)，吊点 (583,68)，钟盘 (583,103)，街灯见道具组交付。各组先交透明层、预览和验证，再通知组装组及主会话。
- M4：validator/ 与 integration/ 已交付，勿重派。隔离结果：标准、桥、钟必经 1880；捷径四项同键补未领最多 690；隐藏额外 80。旧档迁移候选在 integration/LegacyBridge.cs，正式接入需核实旧奖励与结算入口，C1-03 仍为测试夹具。正式数据、导表和游戏规则须统一接入，不允许分散覆盖。
- M4 独立项：按版本详细计划第 6 节，分别在 .agents/plans/m4/skill-drafts/ 做四个新技能的可验证表格草案、regions/ 做余下地区节点与无刷级经验预算、equipment/ 做装备与材料的来源闭环草案。未审批的字段不得直接进入游戏。每项交机器可读输出、可复验命令和差异，写 progress.md。

当上述任务都只剩用户选择或共享接入决策时，报告阻塞，无新任务则静默。不得按固定时间重复派同一项工作。每个自动巡检信号只确认一次。

## 本机巡检

Windows 任务 `DNF-AutoDispatch-3m` 每 **10 分钟**执行一次 `.agents/tools/dispatch-3m.py tick`，仅当前用户登录时运行。`3m` 是沿用的任务和文件标识，实际周期由 Windows 触发器 `PT10M` 控制。跟踪剑士、地图、美术、M4 和选稿回执的 progress.md 及本文件内容变化；变化合并为单次信号，`codex queue --resume` 发回绑定主线程。无变化时不调用模型。主会话收到后检查真实名额，处理后用信号内的 ack 命令确认。程序不执行进度文档里的命令，不自行放开并发限制。状态保存在本机 `.agents/tmp/dispatch-3m/state.json`。`python .agents/tools/dispatch-3m.py status` 查看状态；`pause`/`unpause` 暂停/恢复；`Disable-ScheduledTask -TaskName DNF-AutoDispatch-3m` 关闭。若队列未自动恢复或提示异常，先核对本线程，不反复发送同一条消息。
