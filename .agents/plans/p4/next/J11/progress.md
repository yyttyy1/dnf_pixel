# J11 · 铜矿战斗 · 2026-12-26 上海

已交付 [J11.patch](J11.patch)，SHA-256 `ae79e3335678392d5d96257299dcacd4136e53bf853d402ac563a16bfce9a0ed`。唯一基线为 `D:/dnf/.agents/tmp/p4-j07/Project/`，锁表 `built-input.sha256` 摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。仅在 J11 隔离目录编译及运行，未动正式工程、J07、玩家档或 Git 提交。

**J16 接入。** 在 J07 的新集成副本根执行 `git apply --no-index --whitespace=error D:/dnf/.agents/plans/p4/next/J11/J11.patch`。仅改 `Assets/Campaign/Runtime/` 下 `Combat/MineEncounter.cs`、`Adventure/MineCues.cs`、`Features/boss2/ForemanHud.cs`，复用原 ShowBoss2、MineCues.Draw、TryUpdateMine 接点，无需移动测试文件。J14 通用栏下移到 y≥634 后可完全看到 y=624 的最下轨；单独 J11 保留右上纵深条，原栏仍遮地面最后一截。G05 继续监听 `WallStunned + mine.recoil`，不按反震窗口猜计数。回退：在同一集成副本 `git apply --no-index -R D:/dnf/.agents/plans/p4/next/J11/J11.patch`，或仅恢复上述三份 J07 原件。

**实战差异。** 上下道岔分别让上盾或下盾先冲，另一面盾守侧轨，收招或破势后换班，单盾恢复追击。先看运石手的 1 号及脚标，击倒后仅把标记移到背对玩家或收盾的目标；护链锁住运石手时去掉攻击标记。引锤锁住上/下轨铜栓，出圈断链；提前截锤则保留铜栓。二相内外轨按实际判定给出上下出口，脚边双箭头、叉纹、纵深条和改键提示同读逻辑帧。`MineVentResponse` 锁存这次冲击的真实应对；安全轨、普通挡、背身、灼伤、跳跃与精挡反馈分开。打断、跨半血、重试清除失效提示。沿用原伤害和控时。

**离线核验。** 工程根运行 `python -B .agents/plans/p4/next/J11/Checks/run.py`。校验 J07 所用文件摘要，应用补丁到全新副本，使用 Unity 2022.3.62f3 Roslyn 编译战役与角色，PowerShell 7.4+ 加载战斗、装备和标记源码；Pillow 复原同刻图。最后一次 `.agents/tmp/p4-j11/check-1eyucob8/`：编译通过，只有 M4Game 三个原有未用字段警告。合成档经 CombatBuildFactory；120 Hz 只发 CombatCommand，不改血、坐标、计时。两路×两档肩甲（30 级护灯、锻钢）各 9 个场景，含站桩败退、走位、主动反制、提前打断、跨半血、重试复现及各类防御；另有 23 级两路双盾转火、三套构筑双盾 6 战和督工 12 战，共 [56/56](Evidence/results.csv)。连续攻击的 12 场督工战全部实际判泄压一次；每 12 tick 采一次 HUD，各有 11 次预警。两路跳跃、迎面精挡各反震 148 点，开炉 2220 ms，普通挡与换轨不反震；触发后不再改变本次结果，截锤到下一次举锤之间零泄压。重试统计从重新入场算。

**同刻证据。** [双盾与铜栓](Evidence/switch.png) · [内外轨与打断](Evidence/pressure.png) · [冲击瞬间](Evidence/impact.png) · [事件表](Evidence/events.csv)。截图索引以 `case + tick + Capture` 对齐，例如 C2-A-pit-guard-Jumped：1535 预警、1652 起跳判定、1673 反震、1940 追击窗结束。88 个快照保存在本次隔离目录 `frames.json`，选 32 张并列。图为实际章节绘制调用、动作帧和项目底图的离线复原，顶栏为证据标注，普通预警只示碰撞范围；`Resolution`、`WindowClosed`、`Capture`、`Samples10Hz` 是采样标记。B 路替换显示键名 V/L/B，未验证真实改键设备。未启动 Unity/Player；完整 HUD 遮挡、实机慢帧、声音与真人理解留后期统一体验。

token 用量或压缩阈值不可读取，无法精确判断 90%。本文件兼独占区交接，主会话统一维护共享交接。
