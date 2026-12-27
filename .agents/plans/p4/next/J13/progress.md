# J13 · 月痕深庭（2026-12-26 上海）

**已交独立开发包，待 J16 接入。** [同刻离线合成](court.png) · [规则与编译记录](checks.txt) · [三处局部补丁](court.patch) · [原创效果表](Assets/Resources/P4/beast4/court-verdict.png)。只读 J07 `built-input.sha256` 摘要 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`，验证对所读工程文件逐一核摘要；未改候选、根工程、共享记录或玩家档。

## 集成

1. 在 J16 隔离工程根应用 `court.patch`（标准 `git apply`，路径以 `a/Assets/`、`b/Assets/` 开始）。仅更新 `Assets/Campaign/Runtime/` 内 `Combat/CourtEncounter.cs`、`Adventure/CourtCues.cs`、`Features/boss4/KeeperHud.cs`。`CombatSliceView.Draw`、`M4Game.FightHud` 已有入口，无需增加调用。以 `4a71e758fb4dfa94` 开头的 SHA-256 为含青盘前景外沿和漏斗的补丁。
2. 将本包 `Assets/Resources/P4/beast4/court-verdict.png` 与同名 `.meta` 按相对路径加入。1536×576、8 列 4 行、50 ms/帧、32 PPU；从上到下为受击、落空、开核、碎镜。沿用 J07 的三种怪物和 8 张角色表，表现从战斗快照采样，不消耗公共队列。`court_echo` 的预警/攻击/成功打断事件保持原语义；已与 J14 声音、G05 回响对齐。无需动表、存档、场景或公共脚本。
3. 回退：在同一隔离工程反向应用本补丁并移除这两个新增资源文件。`Checks/`、`Art/`、证据图片和记录不进运行工程。

## 新玩法与判定

- 复写吏落笔前可破势截断，击杀也可清除本体的墙。也可留吏，等实体成墙再从一侧完整穿到另一侧：同一道墙的原亮口仅一次使存活镜影失去正面防护 1.25 秒。此时能从正面打中蓄力真身，映月照常落地。提前穿预警、贴边、砍开的通路、被击退均不授予碎镜窗口。晨星台先上，暮星台先下，下一次落墙换边。普通房和双镜房使用改键标签、可截笔标志、盾面破碎以及剩余时间提示。
- 二相保留 1.05 秒封墙预警和落墙后 1.2 秒回刻。先采样玩家脚底，再结算单次事件。旧圈命中出红叉；只撤离或提前离盘显示空盘；正挡另有明确文字；仅结算时站在青盘内才出青星、消墙、拉回、开核 2.65 秒。等待时用漏斗，避免提前报开核。青盘空心外沿和亮口箭头置于前景，减轻守晷人披风遮挡。HUD 占用既有 `(198,150,884,48)`。

## 已验与边界

- 复验：在 `D:/dnf` 运行 `pwsh -NoProfile -File .agents/plans/p4/next/J13/Checks/run.ps1`。它在 `.agents/tmp/p4-j13/` 新建本地副本并应用交付补丁；先用 Unity 随附 Roslyn 编译 Campaign 与 Characters，再对实际规则、HUD、场地层做离线检查。最终 `run-ee3bb565` 通过，只有既有 `M4Game.cs` 三项 CS0169。测试夹具复用项目的 `BattlePilot` 和 `RenderProbe`，装备来自 `Campaign.json` 和 `CombatBuildFactory` 的合成档，无强制扣血、传送或强制相位。`V` 是测试替换的破势显示键。
- 两分路 × 两档（A 与旧制短剑）均过站桩败退、走位保命、主动反制、提前截笔、跨半血、重试复现。20 次定向回刻各仅一次预警和结算；站旧圈逐风受 103.20、低装 86，另四种处理均不扣血，只有站稳成功。验证亮口交替、穿口后正面实伤、折返不延长、暂停重绘、跨章清图和资源释放。两路 × A/B/C 三种现有装备组合 × 精英/首领 12 场命令回放全胜，6 战首领均自然换相，回刻共 10 次。三种为 J07 合成装备样本，非 G03 合流后的完整旅程。
- `python -B .agents/plans/p4/next/J13/Checks/frames.py .agents/tmp/p4-j13/run-ee3bb565` 可重建本轮对照图，新跑替换最后一个目录。图为同 tick 采样的场地标记、角色姿势和 HUD 文字节选，未包含通用场景层及全部技能特效。原创效果用私有副本 pixelfx，`python -B .agents/plans/p4/next/J13/Art/build.py` 重建，检查 1/1 通过。未启动 Unity 或 Player；真实改键、低帧率、声音和整包遮挡留后期统一体验。

token 用量或压缩阈值不可读取，无法精确判断 90%。本独占包作为交接，未提交 Git。
