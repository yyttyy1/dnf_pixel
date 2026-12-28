# 暮铃镇 · 剑士单机版画面精修分工（2026-12-28）

用户要求将优化实际分派给子智能体；人物遮挡先看端游表现，另做伤害字设计。总协调负责分工、验收及归档。继续停用自动巡检。不改旧包、真实档、玩法和镜头，不提交 Git。

共用工作提示：以只读 `.agents/tmp/p4-battlebuild/run-battle01/Project/` 为底，按原相对路径只写 `.agents/plans/p4/solo/Polish<组名>/overlay/Assets/Campaign/` 的指定区段，新增文件带 .meta。临时文件在 `.agents/tmp/`。每组向 PolishJoin 提交差异与自查；同文件各区段由合流组做三方合并。各组不得改其他人的草稿、父本及公共工程。

## 画面目标

Deliverable game，Unity 原实机 / 同输入前后对照。Anchor `Builds/暮铃镇-战斗三案实录-20261228-150135/画面评估/破势命中.png`。使用用户项目的像素网格、画布、相机、材质、原创角色、动画与配色，在现有引擎验证。

- FRAME 1280×720 原比例，战斗缩放 0.68，站姿约 95 px，脚底坐标与地图一致。首战留出脚下进退空间，第四章按约 2083 ms 左向破势校验。
- PLANES 远景亮点落在现有场景灯盏、树荫、反光等处；地面预警边线高于底图、低于身体；角色按脚点纵深；数字以对象脚点、头顶高度为基准。刀光和脚影不计入玩家剪影。
- SHAPES / FORMS 对照四档脚影，站定与跳跃保持地面接触；仅前景实际遮挡区用合并后的外缘，不勾换装层内缝。七个跳字位需分配间隔，避免连击叠字。
- MATERIALS / LIGHT 沿用城镇和关卡既有材质色阶，灯光不铺全屏滤镜，冷蓝剪影与暖色预警分工。数字有暗描边、短投影、分档高光，与战斗界面配色相应；受击保留负号。
- MOTION 同节拍 60 Hz，二渡转三渡不闪待机。保留真实战斗时间，重击弹出、短读、回落，连击与实际扣血对应。
- QA 旧 #142、左右练习 #44/#348、首战预警/受击、A/B/C、南门与冒险册、首胜结算和重开。实机与离线检查分开记，不将自动输入当真人手感。

## 依赖与独占范围

| 组 | 可复制的任务与边界 |
| --- | --- |
| Ref → Depth | [先核对端游剪影实图](../PolishRef/README.md)，再制作 CombatSilhouette 和 CombatSliceView 遮挡区段；只借鉴表现方法。 |
| Motion | 处理 HeroMobilityArt 的续招、LayeredHeroSprites 的姿态与实体层接口，向 Depth 提供 SilhouettePart。 |
| Warning、Rail | 处理 CombatSliceView 预警区段、各章地面与打击分层；第二章 Rail 同步转移两套界面轨道提示。 |
| Hit → Digits | 先改 BattleReport、ReportHud 与 FightNotices 的伤害锚点和错位，再以 Hit 为底做原创手绘数字及跳字节奏。 |
| Hud | FightHudSkin、Forge 的战斗信息层级；保留三案。 |
| Scene | BattleAtmosphere 和 CombatSliceView 的脚影、背景接入，依据 11 张底图安排局部光与动效。 |
| Town、Reward | 前者处理南门和冒险册，后者处理 BattleResultHud 的结算显示，不改发奖判定。 |
| Join → Build | 由 Join 唯一合流编译并冻结，Build 独占 Unity，新建独立 Win64 包、资源检查、归档恢复及校验。 |
| Film、Studio、QA → Review | 从同一新包并行隔离采集守晷人、开关刀光练习和首战/城镇，最后生成可离线查看的对照页。 |

## 2026-12-28 · 数字外观与实机流程增补

用户继续要求收紧字距、录制游戏实机流程、可切换多套伤害数字、自商店随机道具购买数字礼包，并参考多种玩家好评的表现。二版 `PolishJoin02` 仅做紧字距中间冻结；三版由 `join_three` 独占合流。以下为并行任务提示，源码只写对应 `overlay` 及本组临时目录，不改父本、原有成品、真实存档或旧清单。

| 依赖 / 独占目录 | 交付目标 |
| --- | --- |
| `PolishDigitRef` → `PolishDigits03` | 复核[玩家反馈和官方实图](../PolishDigitRef/README.md)，独立设计 6 套原创字形和色阶，沿用 `PolishDigits02` 的 14 / 17 步进及字面与描边分层。战斗、试穿共用图集，`PolishDigitCard` 核验可读性、制作 3×2 预览。 |
| `PolishDigitSave` | 独占角色永久解锁、使用中样式及交易。0 晷刻和 1 霜棱免费，2 星裂、3 炽锋、4 珠露、5 街机每包 20 金币等概率开出未拥有的 1 套，集齐停购。扣金、解锁按角色原子保存；实测新旧档兼容、余款和失败分支。 |
| `PolishDigitUI`、`PolishDigitHook` | 前者在桂婆婆原店追加随机道具、六套预览、礼包确认及键鼠；后者只负责角色页 `P → X` 快捷入口与 `ReportHud` 应用所选字形，战斗 HUD A/B/C 独立。 |
| 四组 → `PolishJoin03` → `PolishBuild03` | 核验父本 `run-battle01` 与二版，离线联合编译，冻结新清单，获协调人放行后单独建立 `run-polish03`。验证 Player、着色器和数字接入，实解恢复工程。 |
| `PolishFlow` + `PolishLookQA` → `PolishMovie` | 隔离身份、新档自动操作，真实游戏连续帧从城镇开始，选关、首战、首胜、回城、商城开包、启用和二战。同步记录游戏本身音频事件，原速 MP4；鼠标、取消、重启、集齐另测。 |
| 同一 raw → Film、Studio、QA、Review → Build | 动作、第四章和首战回归都以最终版本为准。协调人核验视频和实拍，构建组封包；不启用巡检，不代替玩家确认美术偏好。 |

## 2026-12-28 · 负字距、交易实录、战斗减字与首领预警重绘

巡检保持关闭。按下表在 `solo/` 各自独占目录落地，试验与游戏档只在 `.agents/tmp/` 的分组副本中进行。主会话负责核验、交付路径与项目记录。以下工作保留先前冻结版本，不替换用户档、旧成品或正式仓库父本；不推送。

| 独占范围与依赖 | 任务与验收 |
| --- | --- |
| `PolishSpacing04` + `PolishCard04` → `PolishJoin04` → `PolishBuild04` | 以 03 六款为底，只改 ArtDigits.cs 的字距和叠压分隔；核验连续相同数字、正负与小于号、弹跳和商城共用。冻结 04，校验 Player 供平行实测，后续 05 接替成品封包。 |
| `PolishFlow04`、`PolishMarketVideo` | 各录一条连续游戏视频。流程含开包、启用、二战；交易单片含商店买入、随机礼包、拍卖行买入、寄售与撤回，区分 NPC 与真实玩家。按本局事件回混游戏音效。04 确认负距，05 另录含新连击的流程。 |
| `PolishFilm04` + `PolishStudio04` + `PolishQA04` → `PolishReview04`，`PolishLookQA04` 并行 | 留下 04 同帧对照、首战/鼠标/八格奖励、存档角色隔离与开包验证；04 实录作下一轮减字和改圈的对照。 |
| `PolishSignals05` + `PolishCombo05` | 由前者去掉 FightNotices 的攻略横幅、逐怪出招播报和多余教学，保持特殊机关与时机。后者独占 NoticeReport 区段及 ComboArt.cs/.meta，原创像素连击字，分级弹入、回落和退场。 |
| `PolishRedRef05` → `PolishRed05` + `PolishBossFx05` | 先查端游实图，再独立重画 CombatSliceView 常规预警和 CourtCues 回刻、青盘、封墙。固定危险范围，内红向外蓄满，命中同步，不抄素材、不改判定。 |
| `PolishJoin05` → `PolishBuild05` → `PolishCapture05` / `PolishFlow04` | 合流组按区段合并 3 个原文件、增加 2 件，核对清单和编译。第四版退出 Unity 再构建第五版。实拍同一场守晷人，检查 #142 遮挡、#630 连击、#1010 双提示位置与预警分阶段，复核流程后交付独立包。 |

## 2026-12-28 · 商店去侧栏、拍卖、南门、结算和金币

截图标注为桂婆婆「买入」右侧的完整常驻交易区。以下各组独占 `solo/Polish*06/` 同名分区下的 `overlay/Assets/Campaign/Runtime` 改稿与组内工具，临时副本用 `.agents/tmp/`，禁止改旧冻结、父本、旧包、真实档、自动巡检和 Git 历史。只借鉴浏览→点物品→选择数量→确认的交互，素材自行设计。父本 `PolishJoin05` 冻结摘要 `da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15`，跳过 05 单独打包，04 已过 Unity 验证，仅作对照。

| 并行提示 / 独占范围 | 接入目标 |
| --- | --- |
| `PolishShop06`、`PolishAuction06` | 去掉右侧常驻购买面板。全宽格子货架 / 拍卖列表，鼠标点击或 Z 弹出数量和总价，取消保留浏览位置；检查材料、装备、礼包、寄售和撤回。 |
| `PolishGold06` → `PolishMoney06` + 各页作者 | 1 个原账本单位折算 100 金，统一 `GoldText.Format` 千分位，兼容老档和交易；首通与回响实际收入翻倍，章 1~4 每关 6,000 / 9,000 / 12,000 / 15,000 金，回响 8,000。核查金额上限、礼包 2,000 金、余额与消息一致。 |
| `PolishPortal06` + `PolishPortalArt06` + `PolishTravel06` | `gate` 脚下椭圆 (720,764) 半径 46×18；南门独立光效，走入弹页，无靠近提示。取消、出生、回城须防止误触；传送页表现出关卡去向、进度和可用动作，保留候钟埠 `south_ring` 独立行为。 |
| `PolishResult06` | 改结算标题、奖励槽、入账大数字、战绩与操作，按账本实收，兼容失败和八格奖励。 |
| `PolishJoin06` → `PolishBuild06` | 合流组独占区段合并、离线联合编译与冻结。构建组独占 Unity 正式构建，验证恢复并输出独立 EXE、ZIP；第四章 D3D11 实录由其下派。 |
| `PolishQA06` + `PolishTradeQA06`、`PolishMarket06`、`PolishFlow06` | 新存档隔离验收南门与首胜、商店与拍卖键鼠及交易。预演先查版面，再取同版 raw 实录交易和流程，复核实拍与完整解码。主会话负责调度、验收、交付与归档。 |

## 2026-12-28 · 入口减法、交互键和按钮对齐

南门只留能看见地砖的浅青光圈，出生和回城脚点改为 (720,716)，向下进阵开启。取消后先出圈再进；`south_ring` 另作候钟埠入口。默认交互键只在按键设置的「交互 / 确认 / 拾取」一行显示，随改键更新。城镇、战斗、交易、结算和随包说明均隐藏交互键提示，保留原操作。

| 并行提示 / 独占范围 | 接入与复核 |
| --- | --- |
| `PolishZTown06`、`PolishZMarket06`、`PolishZFight06`、`PolishZSettings06` | 基于第一层联合稿清理键名提示，并由 `PolishJoin06` 保留合并基线。编译后 `preview-umbwt31h` 是按钮改稿父本。 |
| `PolishButtonCore06` | 只改 `Adventure/TownFrames.cs`：按最终字号校正中文字面中心，连同阴影平移；保留图标、按下反馈、原按钮热区、正文位置。 |
| `PolishButtonOther06` | 独占余下的独立控件绘制。复查禁用按钮、自绘页签、原生按钮、数量和翻页对齐，避免共用按钮重复位移。 |
| `PolishJoin06` → `PolishMarket06`、`PolishQA06`、`button-measure06`、`polish-buttonstyles06` | 重放前两层、校验父本后合入按钮层。用隔离实机核实四个商店标签、导航、拍卖、数量、传送、结算及三种皮肤。测量组仅在自己的临时目录写截图对照和数据。 |
| `PolishJoin06` → `PolishBuild06` → `PolishCapture06`、`PolishFlow06`、`PolishMarket06` | 复核后才冻结。只建新的本地播放器及 ZIP；各组错峰实录，不碰旧包、真实存档或暂停中的巡检。 |

## 2026-12-28 · 译文预留与验收

新界面须按实际字体预留译文空间。`PolishTextCore06` 维护 `TownFrames` 测宽、缩放、换行和字面居中；`PolishTextFit06` 处理独立页面、按键双栏和日韩字体回退；`PolishTextTrade06` 处理商店、礼包及拍卖的弹性布局。三组基于按钮层并行，由 `PolishJoin06` 合流。先保留图标、金额、页码与键名的净区，用剩余空间布置文字。按钮左右各留 8 px，双行至少留上下合计 10 px；空间不足时按完整文字元素省略并保护末尾快捷键。

首轮中英德法试排 20 张、1,128 次绘制、215 种文本，常规页面未测到越界或省略。另测日韩字体。分页长标签曾贴边，改为允许页签向页码区借宽并限制双行高度，最终德法实拍已复核。中文礼包底行四段文字中心偏差不超过 0.5 px。结果与版本见[合流记录](../PolishJoin06/progress.md)。
