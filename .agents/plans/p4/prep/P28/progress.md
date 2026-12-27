# P28 · v1.1 C3 四地原址挑战 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`。四精英合编、双职手动指令、原址进退、一次纪念框已在隔离副本通过。交龙作为 **C1 后的 C3 开发输入**；未开正式入口，未改候选、根工程、其他包或真实档，未启动 Unity / Player，未提交。

## 接口与接线

- [HuntFrame.cs](Runtime/HuntFrame.cs) 定义 `DnfPixel.SideHunts.IElite`、`HuntFrame`、命中来源及预警矩形；[HuntBattle.cs](Runtime/HuntBattle.cs) 复用 `BattleSimulation` 的 120 Hz 移动、命中、召唤、耗蓝及防御。每步先让玩家行动，再由精英读取实际命中；重试重建战斗、重置精英。输入脚本仅在 [Verify](Verify/SideHuntCheck.cs)。
- [HuntCampaign.cs](Integration/HuntCampaign.cs) 与 [wire.py](wire.py) 只在 J09 的 `TownRumors.Chapter(n).Done` 且原址对应时提供第二行挑战，默认返回街上。未救援时保留原塔墙路径；救援后保留 `ClueHidden`、全街灯与救援记录，重新允许在旧址追踪、靠近和打开回访。`WorldDriver.Sync` 对上一帧的 `huntReturn` 判断后才更新 `game.Hunt != null`，仅精英战回原地。J23/J25 其他回程仍 `Nav.Reset()`，J43 仍 `AfterRoom()`，未改 `QuayTravel.cs`。
- [HuntView.cs](Integration/HuntView.cs) 接图鉴、剪影动作、场地预警和结果页。按章 `cracked_wall` 引灯匠 → 归灯、`shift_board` 脱钩车 → 止轨、`ferry_pier` 引潮贝 → 平潮、`star_well` 校时官 → 留刻。只向当前角色 `unlockedFeatures` 原子写一次 `cosmetic.side_hunt.1…4`；不增加首通项、材料、经验、回响或战斗计数。写锁可重试，可明确放弃本次未落盘纪念。

## 实测与复验

从根执行 `python -B -X utf8 .agents/plans/p4/prep/P28/verify.py`，依赖 Python / Pillow、Git、Node、.NET 8 和 G08 使用的 Unity 2022.3.62f3 托管引用。入口先核 [24 项清单](evidence.sha256)，三次独立构造新副本，运行后比对各组输入、补丁、产物和日志；每组另建 `patch-*` 私有副本，用 `git apply --no-index --whitespace=error` 逆贴及正贴并重核 39 项。单跑用同目录 `run.py` 加下表参数。`T=.agents/tmp/p4-prep-p28/`，日志归档只将 CRLF 归一为 LF。

| 输入与单跑参数 | 本次目录（相对 T） | 规则实测 | 证据 |
| --- | --- | --- | --- |
| J23，默认 | `hunt-h4jys5p_` | 203 项；剑士普通线 Lv50 四地，召唤师 Lv10 首章 | [188 输入](evidence/j23/inputs.sha256) · [结果](evidence/j23/run.log.txt) · [补丁](evidence/j23/SideHunts.patch) |
| J25 + P23，`--preview` | `hunt-b4qmans_` | 309 项；剑士普通线、召唤师桥线均 Lv50 四地；导出及双校验通过 | [228 输入](evidence/j25-p23/inputs.sha256) · [结果](evidence/j25-p23/run.log.txt) · [补丁](evidence/j25-p23/SideHunts.patch) |
| J43，`--j43` | `hunt-fvpn6kej` | 204 项；剑士钟线 Lv50 四地，召唤师 Lv10 首章；已走 `AfterRoom` 版本 | [193 输入](evidence/j43/inputs.sha256) · [结果](evidence/j43/run.log.txt) · [补丁](evidence/j43/SideHunts.patch) |

`inputs.sha256` 相对 `.agents/`，各组 `changes.sha256` 相对该次目录，`evidence.sha256` 相对本包。逐件读回复核通过，三份补丁均完成逆贴、正贴、39 项重核。候选 `candidate.sha256`：J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`；J25 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`；J43 `628ff87bf52bab4fbdd73646a820e5de28c76dc551ecc9e2036d1510a0276b73`。只取用到的文件并核哈希。编译仅有 `M4Game` 三条 CS0169。

- 首次合编保留原输入后端，[技能实测](evidence/j25-p23/smoke.log.txt) 破势、铃鸮可截断引潮贝并返还实扣，挑星命中产生硬直但不触发退蓝，远岫及普攻不触发。二次合编只在副本替换 `UnityKeyboardAdapter` 的读键端并于结束恢复，用 `InputRouter` 将普攻改为 B，经真实 `WorldDriver` 与 `CampaignControls` 回放按键。无输入败北、暂停、撤回、失败原址重试、双桥态可达、首胜写锁、重读和再战通过。首章另测写锁后放弃，内存引用及盘上字节不变，再战才入账；二至四章解除写锁后确认入账。每组剑士在精英后进入一次普通回响并撤回，落点恢复镇口。
- 主线为**合成进度**，按必需表注入 36 笔普通 16 战或桥/钟 14 战（首章对照 9 笔 4 战），未重打全旅程；首章通过原 `WallStunned` 结算入口触发救援，后三章用现场谜题处理器。逐战不发战役信号，重读后移去纪念标记再编码与挑战前完全一致；重复胜利未改档案字节。

## 合入顺序、待验与回退

1. C1 后在最终私有候选对齐 J09、职业装配、P23 和 J43 的锚点。三份差分是**三种基线的替代方案**，不串贴。正式合流版用 `wire.py` 的七处文件接线重新核对并生成差分，锚点不唯一立即停。`run.py` 的 `integrate` 为副本构造参考，勿直接覆盖合流版整文件。
2. 对照 [J43 变更清单](evidence/j43/changes.sha256)：补丁含七个既有脚本、P28 Runtime/Integration 与 P24–27 各 Runtime、所有新增 `.meta`。另按清单复制 P24–27 `Art/elite1…4.png` 及 P25 `Art/railshield.png` 五张原件到 `Assets/Resources/P4/SideHunts/`。按 128×128 单帧、32 PPU、Point 取样；五图尺寸与 Alpha 极值已核。不要纳入 Verify、合成档或测试后端。
3. 三条独立基线不代表 J26/C3 同版验收。仍须同版核双职完整三路、换席、候钟埠五门、回响实结算、图鉴/HUD 导入与遮挡、实机输入和手感。失败时丢弃该私有候选，从接入前快照恢复；仅对精确匹配的单基线可逆贴对应补丁，五张 PNG 另按新增清单回退。保留已提交隐藏与纪念记录。

token 用量或压缩阈值不可读取，无法精确判断 90%。本阶段按独占范围在此交接。
