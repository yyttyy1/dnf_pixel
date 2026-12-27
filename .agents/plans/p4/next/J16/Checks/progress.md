# J16 · 新档至终局、交班和重进

2026-12-26 上海。**同版单路离线检查通过**。`D:/dnf` 的 `master`，仅写本包和 `.agents/tmp/p4-j16-checks/`。合成空档，种子 `20261224`，追击 `build_a`，普通山道，后三章 `AAA`。完整证据在 `.agents/tmp/p4-j16-checks/run-0e3nxz_b/`。

| 节点 | 必需权益累计 | 实战房累计 | 等级 | 累计经验 | 首领战输入 tick |
|---|---:|---:|---:|---:|---:|
| 暮铃山道交付 | 9 | 4 | 10 | 1,880 | 713 |
| 回声铜矿交付 | 18 | 8 | 35 | 17,043 | 1,824 |
| 逆潮裂谷交付 | 27 | 12 | 65 | 44,236 | 1,513 |
| 晷心深庭交付 | 36 | 16 | 90 | 76,433 | 2,411 |

- 出生在南门，沿白石前场走到接战点，首章守门人实战观察到二相 `IsAttacking`。各步核对奖励键、累计经验、等级和实战房计数，完成后核齐表中 36 笔必需权益。31 次整备操作全部成功。每笔结算后重新构造 `Campaign`，连同整备、撤回、首胜与重战共 40 次读档；独立确认主档读取状态为 `Current`，内存编码、主档和备份字节前后一致。
- 山门四项条件均齐。试炼中途撤回不记胜，读档重进回到第 0 tick。首胜及再战各经过 6 拍、1,953 个输入 tick。首胜未确认不写，持有 `.writer` 时保留同一次胜利，解锁后确认，唯一进度差是新增 `ending:ENDGAME_TRIAL`，备份等于原主档。旧凭据失效。读档可重读《留门》，回街再挑战，无新凭据，持锁仍能确认回镇，再读档后主备文件逐字节未变。

复跑（仓库根，Python 3.12+、PowerShell 7.4+，需保留 J07 固定回放输入）：

```powershell
python -B .agents/plans/p4/next/J16/Checks/run.py --sha256 f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60
```

`run.py` 只从 `.agents/tmp/p4-j16/Project/` 复制 Assets、Config、Packages、ProjectSettings、Tools；原件与副本运行前后 1,924 项同一清单 SHA-256 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。各次使用全新临时目录，只有通过才写 `pass.txt`。`source.sha256`、`mirror.sha256`、`inputs.sha256`、`compiled.json`、`rules.log` 分别保留源清单、副本清单、夹具输入、编译清单和逐步结果。

| SHA-256 对象 | 摘要 |
|---|---|
| Campaign.json | `10de2a98dd8f16b04037f5504b8c5d4611acf3631924280212b627d38cb4f077` |
| CampaignTables.cs | `6200ef554956ffb60a01d0b8887975b4431785f8ea8d4ed6c73472aad1a17275` |
| inputs.sha256 | `456d90c8a71c2b25ba94ed01a84236afd87ea0cc04302ed20c895e6e4b8d093c` |
| rules.log | `b8a94d756e60f767bb36208548e1984af9ac64e84da032066202cd9bb6575a74` |

边界：复用 `.agents/tmp/p4-j07-replay/run-ufdbcmuh/` 已核摘要的 `BattlePilot`、`TrialInputs` 和单路整备/检查点。J07 胸甲下单仍在首章首领前，装备在章末。`rules.ps1` 联编候选 74 份运行时源码及 3 份夹具。按键和方向由脚本提供，真实 `WorldDriver`、双掩码、`InputRouter`、`CampaignControls`、120 Hz 战斗、掉落、进度和存档结算。J15 `Homecoming` 在无界面场景壳中执行，菜单动作直接注入；整备和中途撤回调用原服务。没有注入经验、过关、物品或胜利。早期夹具分别因前场步行预算过短、交班关闭后漏掉首帧同步而停下，已改用 J07 的 40 毫秒前场步长和返回街道后的正常空输入帧，未改候选。

未启动 Unity 或 Player，未验实际 UI、硬件输入、声音、真人体验及后批矩阵、经济和迁移。token 用量或压缩阈值不可读取，无法精确判断 90%；依独占写区仅在此交接。
