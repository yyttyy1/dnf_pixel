# P07 · 后三章原画播放桥（v0.8 隔离候选）

2026-12-26 上海，`D:/dnf`，master，未提交。仅写 P07 与 `.agents/tmp/p4-prep-p07/`，未启动 Unity、Player、读写用户档或修改 J16/根工程。token 用量或压缩阈值不可读取，无法精确判断 90%。

**三章最终素材实物联验通过，等待总协调合入前核验。** J16 基线 `Assets/Campaign/Runtime/`，按现有 Win64 编译参数只取引用与宏；Roslyn 编译全部 153 个战役源文件通过。测试用只记绘制指令的 `checks/Sink.cs` 替换渲染端，事件和状态跑 J16 实际战斗源码及 `Assets/Data/Campaign.json`，部分场景设定初始血量、阶段与站位，不是 Unity / Player 或真人试玩。最终运行副本 `.agents/tmp/p4-prep-p07/verify-cw_ciy3y/`，回放报告 `PASS: 24 cue bindings; 220 slices; 3 renderers`。24 种事件/detail/anchor 绑定全触发；220 张均来自本次实际三套 PNG。实测零扣蓝、暂停重画、投掷源/落点、刹停尾帧、实际栓点、热反击、未达成/达成反流、复写吏预警/成功打断、双镜同发、死亡、换相、开核窗口、旧回刻、重试和切房；坏图/坏表保持空绘制。像素替身验证剪切行列、格内 pivot、帧 alpha 和层级，完整程序集的最小接线编译通过。

本轮六个源文件 SHA-256（P07 的 `changes.json` 同时记录了隔离副本逐文件值）:

| 包 | PNG | JSON |
|---|---|---|
| P04 mine | `5d6e45b9e05ecc22282c3e1bbb55c07fc1b701d8270d2e9ccbdb70f846ca82a1` | `2b184505017705c3b84b91d954b894f845263e92d086cdb8e45a51c281469ce7` |
| P05 rift | `f242c0c7f291731638076cd3f21fa58757bb2812a300be950209f9a22ed39a65` | `9865da347e22ce05fdb9813af41848689dad4271d1c00f93468db40862251676` |
| P06 court | `e68a413201bb95e4c70ce830525533bb8743e7fd359c4be85a0677edc17314a8` | `a72b51c3c300cfbfe12a2a54ca6b5a6d97f626550d7a93ada9784169d57a7ecd` |

P04 与 P05 的源 JSON 字节原样进隔离副本，Resources 文件名改为 `*-clips.json`；P06 也按此命名。运行副本每个 PNG/JSON 与对应源的 hash 完全一致；P06 `court.png.meta` 和 `court.json.meta` 保留各包元数据，其余缺失元数据从 J16 首章图集导入设置派生出独立固定 GUID。完整基线输入 hash 详见 `.agents/tmp/p4-prep-p07/verify-cw_ciy3y/input.json`；两处替换文件前后指纹和其余隔离差分见同目录 `changes.json`、`wiring.patch`。**无合成素材进入本次副本。**

## 接入

- [ChapterSkillFx.cs](ChapterSkillFx.cs) 只消费 `Campaign.Signal` 每 tick 已结算事件和同一个 `BattleSimulation`；开核读 `CourtCoreOpen` 上升沿。现有 [wiring.patch](wiring.patch) 只在 `M4Game.cs` 加现用战斗实例的事件订阅，`CombatSliceView.cs` 加生命周期与绘制。原 `MonsterSkillFx`、预警、判定、战斗时钟和数值不变。
- 在仓库根执行 `python -B .agents/plans/p4/prep/P07/verify.py` 用合成夹具；正式三图到齐后运行 `python -B .agents/plans/p4/prep/P07/verify.py --art mine rift court`。可附 `--project <只读候选路径>`，带该工程的 Win64 `Library/Bee/artifacts/*P.dag/DnfPixel.Campaign.rsp`、.NET 8 和 Pillow。只组包可用 `prepare.py` 同样参数，不需要编译环境。钩子缺失或重复、同路径新增文件已存在时中止。
- 每次在 `.agents/tmp/p4-prep-p07/verify-*/` 生成 `overlay/`（仅新增和改动文件）、`wiring.patch`、`changes.json`（合前与覆盖文件 SHA-256），完整联编另有 `input.json`（参与的 C# 和配置指纹）。合流由龙核对原哈希后只接 `overlay/Assets/`，不要再打差分或重复复制 P04–06 同名 JSON。无 `--art` 时不会把夹具写入 overlay。
- 资源按章惰性读取：源包 `mine/rift/court.png` 和同名 `.json`，副本置 `Assets/Resources/P4/chapterfx/<章名>.png` 和 `<章名>-clips.json`，避开 Resources 同路径冲突。源有 `.meta` 则沿用，无则套用 J16 现有首章模板并生成稳定独立 GUID。PNG 原寸、Point/Clamp、无 mip、无压缩，动态切片 32 PPU。元数据 `frameWidth/frameHeight/columns/clips[]`，条目 `id,event,detail,start,count,fps,anchor,pivotX,pivotY`；帧左上逐行、0 起，pivot 为左上像素。每段一次，不循环。源点随怪脚底；target 锁施法时目标点；point 按事件坐标，栓例外；仅前两者按怪物 `Facing < 0` 翻转。缺图、缺表、非法格数、损坏 JSON 退回现有表现。

## 对照与限制

- 矿：`EnemyAttack` 的矿车随动、投手卸斗与锁点落石两层、锤击、蒸汽；目标落点延至实际 `AttackResolved`。断栓只随 `WallStunned mine.pin` + `MineChainCut` 定位实际栓；反震只随 `WallStunned mine.recoil` + `MineCounterExposure`，蒸汽本身不报成功。
- 谷：仅 `MpDrained` 的正数实扣蓝播抽流，突槌随动至刹停，青闪在恢复态保留尾帧；反流只听 `Interrupted rift_rebound`，复核目标和 `RiftRebounded`。
- 庭：五条 `EnemyWarning` 跟预警态，攻击及打断及时收起；六条 `EnemyAttack` 含实际旧圈回刻，退圈不等于逆转；断笔取 `Interrupted court_script` 的 `TargetId`，开核只在真实窗口开始时播放一次。
- 已验双镜怪独立、死亡/换相/打断、跳帧、原地暂停重画、同实例重试、切房、隐藏、释放、零扣蓝与伪反制。矿/庭排序 1 低于预警填充 2 和角色；谷 -7 高于背景 -100，低于岸线 -6、水区 1。自动检查覆盖切片位置、锚点、透明帧、资源释放与绘制排序。**仍待 Unity 工程实际导入后的精灵可见性、最终遮挡和像素缩放人工验收；本任务未开 Unity 或 Player。**
