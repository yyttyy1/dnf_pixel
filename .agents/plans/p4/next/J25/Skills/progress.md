# J25 / Skills · 女召唤师章节四招 · 2026-12-26 上海

已交 J25。只读源 `.agents/tmp/p4-j23/Project/` 五目录 1,994 项实核，清单 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。同源副本 `.agents/tmp/p4-j25-skills/Project/` 制作 [Skills.patch](Skills.patch)，10 项工程相对路径，无新增脚本或表。补丁 SHA-256 `63c8918be6c6330d90f75da69dd581bd0a7216e71aed58f7878128ae7609385b`。合流者在**独立工程**使用 `git apply --no-index --whitespace=error D:/dnf/.agents/plans/p4/next/J25/Skills/Skills.patch`。J23、J25 Preview 对所涉路径均已正贴并反向 `--check`。J23 原版单贴缺依赖；联编须配 J25 主包的 `ApplySummonHit`、`MineBlocked(..., preview:true)` 和 `Campaign.Command` 将三槽入场快照转交 `SummonControls.Read` 的改动。回退只从新副本重组，勿改已锁源。

|技能|门槛（累计 XP）|费用 / 基础 CD|规则，120 拍 / 秒|
|---|---:|---:|---|
|`summoner_drive` 齐驱|14（7252）|32 / 720 拍|已有火狐。受理拍对主角脚点前后 230、纵深 ±64 各造成 42 × 攻击倍率，空扫有消耗。|
|`summoner_recall` 回哨|22（20823）|12 / 600 拍|任一伙伴。取消待落羽并召回收拢，360 拍内首记有效追令、截令或冲撞 ×1.5；未命中不消耗，合击和群扫不消耗。全员离场取消。|
|`summoner_feather` 落羽|32（38906）|46 / 1200 拍|已有铃鸮。前方 700、纵深 ±88 最远目标，绕过不可选矿盾；无目标不扣。固定坐标，受理后第 36 拍对横 ±110、纵 ±56 各 66 × 攻击倍率，不打断。受击、回哨、伙伴到期、失焦、重试或离房均清标记。|
|`summoner_shelter` 镇场|44（62388）|40 / 1680 拍|已有矿甲犰。持续 360 拍或到期，在原减伤与伙伴 -8 后再减半，最低 1。仍受击，不给精拦或代站盘。|

`SummonPact` 统一四招 ID、等级、费用、时间和伙伴条件。`SummonGrowth` 首级仅 9 项，四招按 G50 分开写入席位投影；`SkillLoadout`、`CampaignHud.Skills()` 使用现有三槽手动装卸和换招，空槽可留空，无自动挤占。`BattleSimulation` 构造复制三槽位置，拒绝跨职、重复、未学；不建剑士时间轴。`GetSkillAvailability` 可查 `NeedsPartner`、`NeedsTarget`；`SummonBar` 依 `SummonSlot(i)` 和 `Key(Campaign.Slots[i])` 读战斗快照及当前键名。终局仍只用基础招，试炼另用 J25/Trial 栏。
`SummonBattle.SummonInput` 先结到时落羽，再处理已有基础指令，再按进房 F/G/H 顺序受理最多一条可用章节令；需地面、未受击、未瞬移，冷却拍数乘构筑倍率四舍五入，独立计时。失焦换 Run 保留已扣 MP 与 CD，重试换 Run 并恢复；无跨房追踪引用。群攻经主包 `ApplySummonHit` 逐敌实伤，每个击杀一条主人 `EnemyDied`；每次有效群扫一条伙伴 `Hit`（`TargetId=null`）及 `summon.hit.ember` / `.mist`（Outcome=`drive` / `feather`，沿用原命令序号）。`SummonGear` 记录 4 招，不叠追令返冷或合击共鸣。

P11 / J52：`SummonPact.HoldTicks(SummonHold)` 已按 0..35、确认 36；`SummonSignal` 为同步事件，`Kind=summon.command.drive/recall/feather/shelter`、`Outcome=cast`，另有 `CombatEventType.ActionStarted` 入队、`Detail` 同 Kind。`Cast=60`，除回哨外对应伙伴 `Attack=62`，`SummonArt` 仅在伙伴 Place 处补收拢、俯冲、站前。已同步 J25、Trial、Guide、Echo、G09、J52、龙。

## 实证与复验

- `[Preview 0f762ece…] + Skills.patch` 和合流版 `.agents/tmp/p4-j25/assembled.sha256` `05179cfd2ce05b01b78350575a9c7758ba6e35ce248d914610c4084b320cf62e` 均过 [Check.cs](Check.cs) 277 断言，含 C2 矿盾连续查询 200 次无战斗事件。后者仅复制实用的 169 项输入（含检查脚本、战役 JSON），见 `.agents/tmp/p4-j25-skills/test-arf8p9_u/inputs.sha256`，清单 SHA `16f5c0793f5cb31c5d05d4578b6ad9a04e89b68b3e59946a73b1a1657d5c795e`。C# 9 / .NET 8 离线联编 0 错误，原 M4Game 三项 CS0169；[测试输出](checks.txt)、[交付哈希](evidence.sha256)。合流版尚非锁版。
- 根目录 `python -B -X utf8 .agents/plans/p4/next/J25/Skills/check.py` 验上述 assembled 版；加 `--stage preview` 验独立叠加；锁版用 `--stage candidate --sha256 <已确认的最终清单哈希>`。每次新建隔离合成档，校验清单和全部被读源码。测试覆盖升级前一分、四选三及重读、G/F/K 改键、拒绝战斗换装、四令实伤与受击、落羽 6 种取消、C4 伙伴位置在盘而主人离盘不反转、主人进盘开核；伤害和盘面采用定向夹具调用真实结算，未作完整旅程回放、Unity/Player 渲染或真人试玩。
- `master@0ae590c` 工作树已有未提交项，仅写约定的独占目录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按授权仅在本包交接。
