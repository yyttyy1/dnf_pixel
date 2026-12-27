# J12 · 逆潮裂谷｜2026-12-26 上海 · 已交付，待 J16 合流

独占包 `D:/dnf/.agents/plans/p4/next/J12/`，只读版本 `.agents/tmp/p4-j07/Project/`。核对 `built-input.sha256` 的 SHA-256 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f` 和所有实际取用的候选输入。开发、验证只在本包及 `.agents/tmp/p4-j12/`。未改根工程、J07、共享表或玩家档。

## 交付内容

- 开场脚距由 100 / 128 / 100 / 118 改为 142 / 146 / 144 / 202 px。近桩仍覆盖原站位；守堤者与桩错开，突槌读条另起高度。司闸开场不动约 1.11 秒开始亮青闪。前两房提示当前破势键，潮眼按分路指向绿带，桩死提示消失，飞扑与突槌仍会打到干岸。失败建议只给当前分路、最后受击对应的一步。
- 一相在拍浪时朝向的背后金框站到 990 ms 即锁定；二相飞扑锁旧脚点，随后跟踪潮印到 760 ms，锁红后约 700 ms 出圈。锁定时没盖住司闸、结算前折返、只站干岸但还在潮印内均不反噬。`RiftEscaped`、`RiftCounterReady`、`RiftExitDepth` 分别支撑离圈、反噬与贴墙撤离提示；落脚处不足 8 px 时提示朝场内走。`RiftStampHit` 用于失败区分潮印与全场回流。保留 `Interrupted/ rift_rebound`、2350 ms 开窗、最多 24 MP、正常破势 1800 ms，打断、跨相、重试清印。
- 伤害填色裁掉干岸；虚线圈在干岸继续显示细边，直到实际结算才消失。头顶读条与 HUD 同步分两段，已脱离后折返会撤销预期反噬。新增原创双闸水花，水桩、突槌刹停、飞扑落点、潮印和反噬按实际战斗时钟播；无新增音频或事件消费。`Art/contact.png`、`Art/frames.json` 和 `Art/engine/src/fx/dnf/rift-surge.js` 是美术留档。用项目 pixelfx 引擎的隔离副本，参考其水纹与飞沫的节奏，自绘双向开闸水花，三轮预览修形。`node tools/check.mjs dnf/rift-surge` 报 1 pass / 0 fail / 0 warnings；`node tools/render.mjs dnf/rift-surge --all --zoom 1 --sheet` 输出 576×480 真透明图集，20 fps、12 帧可见加清空尾帧，32 PPU。

## J16 合流与回退

1. 在新 J07 副本工程根应用本包 `shared.patch`（`git apply --check` 后 `git apply`）。只涉及 `Config/Campaign/ChapterSpawns.csv` 的 C3 七行和 `Assets/Campaign/Runtime/Features/report/BattleReport.cs` 的三条裂谷建议；相邻上下文若被其他包改动，按 C3 行、`rift_ebb/flash/reflux` 分支单独合并。
2. 将本包 `Assets/` 原路径覆盖到副本，只替换 `RiftBattle.cs`、`RiftCues.cs`、`TideHud.cs`，保留三份 J07 `.meta`；新增 `Assets/Resources/P4/beast3/rift-surge.png` 及 `.meta`。不要把包根的验证源码或 `Art/` 导入 Unity。现有 `ShowBoss3(game.Battle)` 已覆盖四房，无新增接线。合入 J14 技能栏避让：原 y=598 遮住下岸，当前 J14.patch 设 y=634，地面最前沿投影约 624，预留约 10 px；本包不重复改共享 HUD。
3. 合完各包表后重跑 `node Tools/export-campaign.mjs`，再校验 JSON 和 `--tables`。J12 单独不改变 `CampaignTables.cs`。回退时恢复 J07 上述三个脚本及两处局部旧行，移除新图集与对应 `.meta` 后重导。无存档迁移。

## 验证及界限

工程根执行 `python -B -X utf8 .agents/plans/p4/next/J12/verify.py`，结果见 [verification.txt](verification.txt)。在新建目录 `check-ujyj6yl_` 完成补丁应用、双导表一致性、全 Campaign Runtime 与 HeroIdle 对 Unity 2022.3.62f3 DLL 编译（仅既有 M4Game 字段警告），再执行实际 C# 战斗及视图命令记录。J12 验证独立于其他第 04 批包。

- 两岸 × 低档/守势 × 六类：站桩失败、只走位避伤、绕背及潮印反制、破势提前打断、自然攻击跨半血、同房重试通过。无调血、调位或强切二相。两档分别回 0 / 14 MP 至满，120 Hz 确认 2350 ms 窗口和仅一次事件；100 ms 采样下追踪与锁红分别有 8 / 7 个样本。
- 两岸额外验证干岸实吃突槌、飞扑；干岸圈内只免汲能；潮印未盖中但出圈；出圈折返仅汲取一次 70 MP；贴墙可走出口；活印重试、锁后破势、二相交替。实跑 `RiftCues` 采样 1,337,312 个水层像素，覆盖全潮、贴岸和贴边潮印；按键显示用 V 替换破势，HUD 使用离线记录器，未读本地键位或播放声音。
- 两岸 × 守势 / 回能 / 追击 × 四房合成装备、真实命令，24 场都击杀全部敌人；六场首领均实际出现二相飞扑、潮印预警与主动判定。依据 J07 真实物品及 `CombatBuildFactory`，各房独立建档，非整旅程存档回放。J16 仍需同版合流验证。未启动 Unity 或 Player；原生字体、合成后画面、听感和真人体验按新指令留到后期统一验。

token 用量或压缩阈值不可读取，无法精确判断 90%。按公共派单只写本包，阶段总交接由龙负责。
