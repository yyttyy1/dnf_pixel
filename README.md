# dnf_pixel

代号 `dnf_pixel`，一个像素风格的 DNF 题材**小游戏**。

## 当前正常入口 · v0.4 / M3 暮铃镇

用 Unity **2022.3.62f3** 打开仓库根目录，打开 [`Assets/Scenes/DuskTown.unity`](Assets/Scenes/DuskTown.unity) 点 Play；Windows 构建为 `Builds/DuskTown/DnfPixelM3.exe`，菜单为 `DNF Pixel → Build dusk town M3 (Windows x64)`。

新档从暮铃镇出发：方向键沿石路自由行走，靠近建筑、断桥、钟楼或山门按 `Z` 交互。道场进入已有手动战斗，公告栏显示主线/线索/已完成变化，工坊与仓库直接复用 M2 规则，旅馆完成明确休整，山门只显示当前真正可进入的路线。第一趟山道首通必得唯一材料“暮铃铜丝绳”；断桥与钟楼只能确认修复一处：

- 修桥：桥面接通，哨塔侧路绕过前两场普通遭遇，直达同一场守门人首领。
- 修钟：铜钟恢复摆动，旧门后可在首领预警时按一次 `Z` 敲铃打断当前招式。
- 两路都能通关；普通通关只点亮镇口灯，诱使守门人撞裂墙救出点灯人后，整条街灯与 NPC 才改变。隐藏事件不提供永久攻击。

存档沿用 `%LOCALAPPDATA%/DnfPixel/profiles/save.json`，M3 升为 envelope v2；旧 M2 v1 会保留等级、装备、材料、配方、强化与预设并补安全世界默认值。临时写入、SHA-256/结构校验、原子替换、`.bak` 与损坏恢复策略不变。详细说明见 [`docs/M3暮铃镇探索与地图.md`](docs/M3暮铃镇探索与地图.md)。

## 保留入口 · 暮铃道场

用 Unity **2022.3.62f3** 打开仓库根目录，打开 [`Assets/Scenes/Main.unity`](Assets/Scenes/Main.unity)，点 Play。`HeroPreview` 只展示角色待机。要打 Windows 包，选菜单 `DNF Pixel → Build training (Windows x64)`，运行 `Builds/Training/DuskDojo.exe`，分发请保留同目录数据与 DLL。

## v0.2 / M1 战斗垂直切片

打开 [`Assets/Scenes/CombatSlice.unity`](Assets/Scenes/CombatSlice.unity) 点 Play，或选择菜单 `DNF Pixel → Build combat slice (Windows x64)` 后运行 `Builds/CombatSlice/TrialMountain.exe`。切片按“巡山偶教学 → 抛石偶组合 → 双阶段守门人”推进；`R` 只重试当前房，旧暮铃道场仍保留在 `Main.unity`。

| 操作 | 按键 |
| --- | --- |
| 移动与纵深换位 | 方向键 |
| 普攻（确认命中回 8 MP，打开追斩窗口） | X |
| 单跳 | C |
| 追斩（20 MP / 4s；朝当前面向位移） | A |
| 破势（25 MP / 8s；打断可破招式） | S |
| 回风守（0 MP / 5s；前 150ms 精准格挡） | D |
| 拾取 / 交互、暂停、重试本房、音效、保存 | Z、Esc、R、M、F5 |

当前状态是**规则可玩**：固定 120 Hz 核心、三类敌人、四动作、MP/冷却、阶段/硬直、失败重试与规则回放均已接入。**正式动作验收尚未完成**：走路、普攻、追斩、破势、格挡和受击仍使用待机合图配合程序位移/倾斜/剑光，敌人使用明确标注的原创几何占位轮廓；键鼠手感与音效听感仍需人工试玩。

## v0.3 / M2 养成闭环

打开 [`Assets/Scenes/ProgressionLoop.unity`](Assets/Scenes/ProgressionLoop.unity) 点 Play，或选择菜单 `DNF Pixel → Build progression loop (Windows x64)` 后运行 `Builds/ProgressionLoop/DnfPixelM2.exe`。城镇面板提供配方、武器强化、四槽装备、预设切换和三层入口；入口与操作已经统一消费 `InputRouter`。

存档正常写入 `%LOCALAPPDATA%/DnfPixel/profiles/save.json`；Unity Editor 自动使用 `.agents/tmp/m2-editor-save/save.json`，独立构建可用 `-save-path <路径>` 指定测试档。写入临时文件并校验后替换，保留 `.bak`；删档需在城镇再次确认，`R` 只重练当前房。字段、版本、迁移和恢复规则见 [`docs/M2养成闭环与存档.md`](docs/M2养成闭环与存档.md)。

当前结果是**规则闭环与 Windows 构建通过**：Lv.1–10 数据表、11 件装备、3 个配方、武器 +0→+3 非破坏强化、确定性掉落、首通幂等、四槽/双预设、Modifier 战斗参数、原子存档和新档三层闭环自动测试均通过。真人完整时间、键鼠手感、最终平衡与 M1 正式动作仍未人工验收。

| 操作 | 按键 |
| --- | --- |
| 移动、攻击、跳跃、追斩、破势、回风守 | 方向键、X、C、A、S、D |
| 交互、暂停、重练、音效、保存 | Z、Esc、R、M、F5 |

先靠近木桩并对齐脚底，再出剑。第二波起，机关脚下的红圈会向外充满，充满时在圈内扣一颗心；可先砍一刀，向上或向下躲开，再回来补刀。打完三波通关，三颗心耗尽则失败。**当前是本地单人训练房**；联机和护石属于后续阶段。

## 设计宪章（第一条）

> **一句话定位：局域网版的 90 版本 DNF。**

以《像素勇士》的城镇探索、建设与隐藏事件为外循环，加入 DNF 90 版本的等级、技能、装备与地下城养成；用归零练习房和团本数值同步守住“伤害不是门槛、职业特色说了算”的终局。任何设计拿不准时问一句：“它让成长改变玩法，还是只把下一关的伤害数字抬高？”

## 项目规模与定位

- **小游戏，非长线网游**：长期成长保存在单次完整旅程中，一个团本作为结局，明确句点，打通即圆满；不设置依赖日活的体力、每日任务或付费成长。
- **后续更新走 mod 路线**（如全职业换新）：横向扩展玩法，不纵向堆叠数值。
- **最终 Boss「抹平者」**：把一切职业同化成均质最优解的存在，收束"特色 vs 抹平"主题。

## 开发路线

- **1.0 完整旅程**：先立住剑士的战斗手感、技能形态、输出节奏与资源循环，再逐步接入 90 级成长、装备构筑、暮铃镇与地区冒险；终局团本同步基础数值，保留构筑效果和职业分工。
- **2.0 护石系统**：在成型的职业特色之上放大特色，落地形态优化为主的护石设计。

## 联机设计要点

- 单人主线保存角色与城镇进度；战斗房间重试时清空残局，归零练习房和终局团本不继承上一房的临时状态。
- 基础数值同步后考察构筑与岗位贡献；先完成两人合作，再扩展局域网组队。
- 团本按职业特色三维度分工：上火山（输出节奏）、压能量（资源循环）、切形态（技能形态）。
- 护石 2 周成型；团本送保底配置，发育线提供个性化选择。

## 设计文档

`docs/` 目录存放系统的计划书与功能方案：

- 《护石系统改造：计划书与功能方案》—— 背景与问题定义、ADR 决策、功能方案参数、版本规划与验证清单。
- 《游戏定位与联机设计·讨论纪要》—— 设计宪章、最终阶段、联机结构、与护石的关系、待确认项。
- [《从暮铃道场到第一座小镇》](docs/从暮铃道场到第一座小镇.md) —— 《像素勇士》玩法调研与首趟冒险提案，尚未实装。
- [《dnf_pixel 项目总体计划书 v1》](docs/项目总体计划书-像素勇士与90养成-v1.md) —— 当前总方向：像素勇士外循环、DNF 90 版本养成、内容范围、联机边界与里程碑。
- [《dnf_pixel 版本详细计划书 v1》](docs/版本详细计划书-v1.md) —— 供后续开发会话执行的版本拆解、初始规则、数据边界、测试与退出条件。
- [《暮铃镇地图美术重制计划书 v1》](docs/暮铃镇地图美术重制计划书-v1.md) —— 当前 M3 地图不达标的诊断、参考画风拆解、Tiled 1.12.2 分层流程、GPT 出图提示与验收标准。

## 开发

### 配置表与导表

`Config/` 放 CSV 源表（战斗、成长、掉落与强化，以及 `WorldArea` / `WorldInteractable` / `WorldRoute`），`Tools/export-config.mjs` 全量校验后同步导出到 `Assets/Data/CombatConfig.json`（Unity）与 `prototype/data/`（网页）。

```powershell
node Tools/export-config.mjs            # 校验并导出
node Tools/export-config.mjs --check    # 只校验，不写文件
pwsh -NoProfile -File Tools/Tests/Run-TrainingTests.ps1  # PowerShell 7.1+，读取已导出的 Unity 配置
pwsh -NoProfile -File Tools/Tests/Run-CombatTests.ps1    # M1 固定 tick、敌人、四动作与阶段规则
pwsh -NoProfile -File Tools/Tests/Run-ProgressionTests.ps1  # M2 掉落、装备、制作、强化、恢复与闭环
pwsh -NoProfile -File Tools/Tests/Run-M3Tests.ps1          # M3 世界事务、双路线、迁移、隐藏事件与交互
```

字段说明、枚举与校验规则见 [`Config/README.md`](Config/README.md)。

### 原型结构

- `Assets/Scripts/Training/TrainingGame.cs` 采集输入，按 120 Hz 消费指令，失焦自动暂停。`TrainingRoom` 管理脚底坐标、纵深判定、机关和房间状态。`Combat/SkillTimeline` 按表推进技能段和命中事件。二者不依赖 Unity，可直接在命令行演算。
- `TrainingView` 负责渲染、脚底排序及受击反馈，`TrainingHud` 负责中文界面。角色继续用现有 IdleV2 合图待机；走路和普攻暂用位移、倾身和剑光占位。正式帧以脚底为锚点、32 PPU，按 `Animation.csv` 的帧名命名，拖到 `Main Camera → Training Game → Action Frames` 即可替换。
- `Assets/Scripts/Combat/BattleSimulation.cs` 是 Unity 无关的 M1 规则核心；`EnemyBrain` 只推进同一敌人状态，`CombatSliceGame` / `View` / `Hud` 只读取快照和事件。规则测试可用固定命令和固定 tick 直接重放，不依赖编辑器帧率。
- `Assets/Scripts/Progression/` 是 Unity 无关的 M2 规则与存档层；`AdventureSession` 包装现有 `BattleSimulation`，`M2AdventureGame` / `Hud` 只提交命令并读取状态。M1 的 `CombatSlice`、旧 `Main` 道场与输入/敌人规则继续保留。
- `Assets/Scripts/World/` 是 Unity 无关的 M3 世界规则：`WorldService` 处理需求、修复选择、原子扣费、路线/传送点与隐藏事件，`TownWalkController` 管理脚底坐标和不可穿越边界；`M3TownGame` / `Hud` 只读取世界标记切换原创像素层。
- `prototype/` 保留早期网页试验。当前正常入口是 `DuskTown`；`ProgressionLoop`、`CombatSlice` 与 `Main` 作为 M2/M1/M0 回归入口保留。
