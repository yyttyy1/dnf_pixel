# dnf_pixel

代号 `dnf_pixel`，一个像素风格的 DNF 题材**小游戏**。

## 开始试玩 · 暮铃道场

用 Unity **2022.3.62f3** 打开仓库根目录，打开 [`Assets/Scenes/Main.unity`](Assets/Scenes/Main.unity)，点 Play。`HeroPreview` 只展示角色待机。要打 Windows 包，选菜单 `DNF Pixel → Build training (Windows x64)`，运行 `Builds/Training/DuskDojo.exe`，分发请保留同目录数据与 DLL。

| 操作 | 按键 |
| --- | --- |
| 左右移动、前后换位 | WASD 或方向键 |
| 沿当前方向出剑 | J 或空格；连续点按可以衔接下一剑 |
| 朝鼠标一侧出剑 | 鼠标左键 |
| 暂停 / 继续、重练、切换音效 | Esc、R、M |

先靠近木桩并对齐脚底，再出剑。第二波起，机关脚下的红圈会向外充满，充满时在圈内扣一颗心；可先砍一刀，向上或向下躲开，再回来补刀。打完三波通关，三颗心耗尽则失败。**当前是本地单人训练房**；联机和护石属于后续阶段。

## 设计宪章（第一条）

> **一句话定位：局域网版的 90 版本 DNF。**

不是模仿 90 版本，而是把 90 版本"伤害不是门槛、职业特色说了算"的黄金状态冻结成可重复的永恒状态——用房间制每局清零，给数值膨胀装上断路器。任何设计拿不准时问一句："这让房间更像 90 版本，还是推向 110 版本？"

## 项目规模与定位

- **小游戏，非长线网游**：一个团本作为结局，明确句点，打通即圆满。
- **后续更新走 mod 路线**（如全职业换新）：横向扩展玩法，不纵向堆叠数值。
- **最终 Boss「抹平者」**：把一切职业同化成均质最优解的存在，收束"特色 vs 抹平"主题。

## 开发路线

- **1.0 游戏原型**：先立住核心玩法与职业特色——战斗手感、技能形态、输出节奏、资源循环，原型职业可玩可测。不引入护石系统。
- **2.0 护石系统**：在成型的职业特色之上放大特色，落地形态优化为主的护石设计。

## 联机设计要点

- 房间制，建房后从 0 开始；单局闭环，无需角色进度存储（跨局留下的是"理解"，清不掉）。
- 自由发育 + 世界 boss 双轨；公共频道邀请组队。
- 团本按职业特色三维度分工：上火山（输出节奏）、压能量（资源循环）、切形态（技能形态）。
- 护石 2 周成型；团本送保底配置，发育线提供个性化选择。

## 设计文档

`docs/` 目录存放系统的计划书与功能方案：

- 《护石系统改造：计划书与功能方案》—— 背景与问题定义、ADR 决策、功能方案参数、版本规划与验证清单。
- 《游戏定位与联机设计·讨论纪要》—— 设计宪章、最终阶段、联机结构、与护石的关系、待确认项。
- [《从暮铃道场到第一座小镇》](docs/从暮铃道场到第一座小镇.md) —— 《像素勇士》玩法调研与首趟冒险提案，尚未实装。

## 开发

### 配置表与导表

`Config/` 放 CSV 源表（`Animation` / `Skill` / `SkillSegment` / `SkillEvent`），`Tools/export-config.mjs` 将其校验并同步导出到 `Assets/Data/CombatConfig.json`（Unity）与 `prototype/data/`（网页）。

```powershell
node Tools/export-config.mjs            # 校验并导出
node Tools/export-config.mjs --check    # 只校验，不写文件
pwsh -NoProfile -File Tools/Tests/Run-TrainingTests.ps1  # PowerShell 7.1+，读取已导出的 Unity 配置
```

字段说明、枚举与校验规则见 [`Config/README.md`](Config/README.md)。

### 原型结构

- `Assets/Scripts/Training/TrainingGame.cs` 采集输入，按 120 Hz 消费指令，失焦自动暂停。`TrainingRoom` 管理脚底坐标、纵深判定、机关和房间状态。`Combat/SkillTimeline` 按表推进技能段和命中事件。二者不依赖 Unity，可直接在命令行演算。
- `TrainingView` 负责渲染、脚底排序及受击反馈，`TrainingHud` 负责中文界面。角色继续用现有 IdleV2 合图待机；走路和普攻暂用位移、倾身和剑光占位。正式帧以脚底为锚点、32 PPU，按 `Animation.csv` 的帧名命名，拖到 `Main Camera → Training Game → Action Frames` 即可替换。
- `prototype/` 保留早期网页试验。当前可玩入口是 Unity 主场景。
