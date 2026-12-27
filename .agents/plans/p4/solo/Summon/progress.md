# J30 女召唤 · 单机实跑 · 2026-12-26 上海

桥 BBB、钟 ABA 两路各 19 胜：新名册创建「铃枝」→ 14 场主线 → 工坊制作、穿戴 → 候钟埠四回响 → 回镇双反面 → 单席抹平者 → Z 确认 → 南门回镇 → 另起进程重读尾页。无产品断链，无产品修复。只读 `.agents/tmp/p4-j30/Project`，2235 项执行前后均核验，`candidate.sha256` 摘要 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`。

| 路径 | 实战输入拍 | 主线手令 / 伙伴命中 / 合击 / 伙伴尾刀 | 四回响同口径 | 终局 | 档案核对 |
| --- | ---: | --- | --- | --- | ---: |
| [桥 BBB](evidence/bridge/results.csv) | 17673 | 239 / 78 / 8 / 16 | 110 / 60 / 8 / 4 | [1117 拍](evidence/bridge/phases.csv) | [57](evidence/bridge/saves.csv) + [重启 2](evidence/bridge/restart.csv) |
| [钟 ABA](evidence/clock/results.csv) | 18340 | 240 / 76 / 8 / 15 | 110 / 60 / 8 / 4 | [1117 拍](evidence/clock/phases.csv) | [56](evidence/clock/saves.csv) + [重启 2](evidence/clock/restart.csv) |

- [桥](evidence/bridge/journey.csv) / [钟](evidence/clock/journey.csv) 1 级练习短杖、0 XP 起步，按门口选项推进。巡山交付后 150 XP、2 权益，选修复地标第 2 项，耗 1 根钟绳；下一次勘察升至 840 XP、6 权益。C1-02/03 补权益，无虚记战斗或通关旗标。四章结算 10/20/35/50 级，1880/17043/44236/76433 XP，2/6/10/14 战，9/18/27/36 权益，末章交付才开山门。
- [桥按键](evidence/bridge/frames.rle.csv) / [钟按键](evidence/clock/frames.rle.csv) 首末拍均计，120 Hz。首房第 1/2/42 拍 D/A/S，钟路 C1-04 第 54 拍 Z 归 `world.bell`。14/22/34/44 级 F/G/H/F 装齐驱、回哨、落羽、镇场；[桥](evidence/bridge/skills.csv) / [钟](evidence/clock/skills.csv) 全部施放，落羽第 2 拍锁定、第 38 拍命中 310。验证命令连续、伙伴攻击按局/伙伴/攻击序号唯一、伤害和逐拍损血一致、死亡归 `player`。[桥事件](evidence/bridge/events.csv) / [钟事件](evidence/clock/events.csv)。
- 同档制作 `signal_belt`、`tide_ring`，穿戴 `ashguard_mail`、`watchman_staff` 与两件原件。四场反制全达成，4 片换两图样、启用两反面、余 0。单人同步基础数值，4 节拍、1 打断、2 换位、末段 77 核伤。钟路单独订阅终局 18 手令、1 伙伴命中（472 拍铃鸮 23），桥路终局只录输入与阶段，未计入上表手令。胜利未确认档与入场相同，Z 后唯一结局，[桥](evidence/bridge/travel.csv) / [钟](evidence/clock/travel.csv) 回 `dusk_town (720,728)`，重启同角色、尾页重读档摘要不变。

**证据边界**：桥路第一阶段 `.agents/tmp/p4-solo-summon/replay-soapvygn/bridge` 在主线 PASS 后停在当时未接的夹具 `Finish()`；[续跑](evidence/bridge/output.txt) `replay-x6e97v2l/bridge` 原样复制同名册与档，核 `main:36` 与 `resume` 均为 `76FE347213F57219EC225BC98DC5CA11EF0A512FD1794E878059B7C6E04FE0E2`，无注入。两进程的战斗 run 编号各自从 1 起。钟路 [replay-hu15xd0k/clock](evidence/clock/output.txt) 在单进程完成全程再独立重启。两路均无网队，桥续跑、钟全程和两次重启监听 System.Net 事件均为 0。

在 `D:/dnf` 新鲜复跑（.NET 8、Python，仅用本地引用）：

```powershell
python -B -X utf8 .agents/plans/p4/solo/Summon/run.py bridge clock
python -B -X utf8 .agents/plans/p4/solo/Summon/archive.py
```

首行各建新档，输出到独占临时目录；新档 UUID、盐和摘要可变化。次行仅复核当前归档。`run.py --continue-bridge` 仅重现上述桥路旧档续跑，依赖保留的原始临时目录。[脚本](run.py) 核 J25 夹具及 J30 149 项编译输入，适配测试键态，复用 J25 战斗断言与 Pilot、EchoPilot、J30/J32 的候钟埠和 RaidPilot 策略。[离线宿主](Summon.cs) 走 `InputRouter → CampaignControls.Frame`，城镇菜单用 `OpenSite/PickSiteRow`、制作装配用实际服务，码头按寻路点移动。未测 Player、Unity 显示、真人或联网。`archive.py --collect` 仅由上述旧临时目录重建归档；`raw.sha256` 留原始 CSV 指纹。`master@0ae590c`，无提交或发布。token 用量或压缩阈值不可读取，无法精确判断 90%；依独占边界在此交接。
