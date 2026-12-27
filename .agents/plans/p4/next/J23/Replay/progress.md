# J23 · 首章双职业离线回放 · 2026-12-26 上海

**终版 6/6 通过，逐拍回放 6/6 一致，无规则阻塞。** 只读 `.agents/tmp/p4-j23/Project/`，五目录 1,994 项，运行前后[候选清单](evidence/source.sha256)与 `candidate.sha256` 逐字节一致，SHA-256 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。本轮 `.agents/tmp/p4-j23-replay/run-yw3laz3a/`，实际参与联编的 164 个候选源、夹具与 Campaign.json [输入清单](evidence/inputs.sha256)摘要 `caa33058471fa904fd75f1d8eaf5ba2b053fd76f2d76bfa9ba6465493080d5eb`。编译只有 M4Game 三个已知未用字段警告。

两次独立进程产生的[五份原始 CSV](evidence/outputs.sha256)逐字节一致，清单摘要 `26f3bbfcaa873fdb9b61777cf8583b4e464b20b8e22873e60af8e09a65dfcfa4`，与初版同值。48,975 拍输入压缩成 2,627 段后已还原核对。[11 项证据和夹具](evidence.sha256)摘要 `e0b578530b37b66c5356d1001c03e20edc71a776e56dc85c3ef4ca60529e50e5`。初版 `f46f730f…d677dc` 快照保留在 `.agents/tmp/p4-j23-replay/run-x2f70y0i/archive/`，仅供对照。

## 结果与口径

- [六路](evidence/results.csv)与[权益流水](evidence/ledger.csv)：种子 20261224，每路新建独立合成档，起始旧剑或练习短杖，不额外整备。普通四房按顺序 Lv1→2→3→4→5→6→7→8→9→10。桥、钟各两房，交报告后确认修复，勘察从 Lv3 到 Lv7（690 XP、四笔权益），没有 C1-02/03 首胜标记。首章交付均 Lv10、1,880 XP、九项权益、仅镇口亮灯。每条路线的首胜、交付和捷径修复后重载；另做救援后重载，合计 52 次。
- [每房](evidence/rooms.csv)与[事件](evidence/events.csv)：16 次主线首胜。召唤三路首胜共 70 笔命令、24 次伙伴命中、三次合击；三次首领战均在第 1,564–1,599 拍持续按 X 满 36 拍，合击的火狐命中剩余 25 HP，击杀归主人，仅一次 EnemyDied、RoomCleared。两职钟路首胜均在第 54 拍按 Z，`world.bell` 打断 `gate_charge`，同次按键未开护阵，不能二次敲钟。
- 每路首领先败退一次。召唤按 D/A/S 立三契后停止输入，首发鸮有一次命中，此后不自动清场。R 重试同房，生命和蓝量回满，钟路仍可敲钟。每次入房和重试检查伙伴、共鸣、护阵、瞬移、合击、冷却清空，契约编号更新；败退不改主备档。
- 每次入房及重试的 `SummonGear` 都是新实例，四项计数从零开始；离房核对其命令、伙伴攻击和合击次数与实发事件相等。剑士各房未挂召唤契约。
- 首章交付后六路各从旧塔回访两次。再胜一次不发奖；再进场让二相首领错开悬铃撞墙，以独占 `.writer` 模拟写失败，反复确认均未结算，解除占用后确认才收到 `WallStunned/gate_wall_charge`，仅一次 +80 XP，累计 1,960 XP、十项权益、整街亮灯。此时没有敲钟；召唤钟路在救援后另敲一次。继续打赢不再加奖，主备内容、内存档、战斗计数均不变；重载后救援不再开放。
- 救援前后均核入口：剑士有 C2-01；召唤测试席无 C2–4 选项，`ChapterGraph.Read` 主支线均空且原因为职业限制，直接 `ChapterBattle.Start` 进入各章第一房均返回 null；试炼与四个回响拒绝进入。后两类检查基于真实 Lv10 条件，不能据此推出满级门槛行为。

## 回放边界

[Replay.cs](Replay.cs) 仅在离线编译时替换 `UnityKeyboardAdapter` 的物理按键来源；`InputRouter → CampaignControls.Frame → Campaign.Tick → AdventureSession → BattleSimulation` 和装备、结算、读档均来自候选。城镇以 `OpenSite/PickSiteRow` 选择入口和委托，前场用 `Trail.Move/UseTrailStop` 接战。没有改敌方位置、血量、AI、伤害、掉落池或角色进度，没有构造通关、伙伴或救援事件。首轮由脚本观察敌情决定按键；另起进程及空档按表读取战斗输入，城镇和败退流程固定。每拍 1/120 秒；[按键表](evidence/frames.rle.csv) 含方向及按钮，首末拍均计入，败退后 R 另计一帧。脚本输入和合成存档不代表真人操作或实机体验；未启动 Unity/Player，未改玩家档、根工程或主候选。

## 复验与回退

```powershell
python -B -X utf8 .agents/plans/p4/next/J23/Replay/run.py --pin 0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22
```

运行 [run.py](run.py) 时传入主包确认的 `candidate.sha256` 摘要。依赖 Python、.NET 8 SDK 与 Unity 2022.3 托管引用；默认 `D:/Unity/2022.3.62f3/Editor`，可用 `UNITY_EDITOR_DIR` 指定。各轮输出在 `.agents/tmp/p4-j23-replay/run-*/`。验证失败时保留 `build.log`、`record.log` 或 `play.log` 和对应 CSV，检查第一个异常房间及拍号。候选内容或清单变动必须重新锁定后才可复验；旧证据不跨版沿用。只有需要替换归档时才运行 `python -B -X utf8 .agents/plans/p4/next/J23/Replay/archive.py run-新目录名`，归档前逐文件核对两次运行结果并还原按键表验证无损。

无产品变更，回退停用本夹具即可；临时档不接入玩家目录。候选若出现职业越界、掉奖或重复发奖，由 J23 暂停开放测试席，回到上次已核副本定位。`D:/dnf`，`master@0ae590c` 未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在本文件交接。
