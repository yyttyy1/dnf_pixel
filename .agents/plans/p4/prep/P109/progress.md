# P109 · 单人抹平者六手令试验

2026-12-26，`D:/dnf`，`master@0ae590c`。交龙 / V12。**仅供隔离验证，默认关闭**。先核 [P80](../P80/progress.md) 只读基线及 [P82](../P82/progress.md) 手令禁用对照；与 P107 对齐费用和山门文案。正式同版仍按 [links.csv](../../journey/future/links.csv)。只写本包和 `.agents/tmp/p4-prep-p109/`，未提交。

## 接入及回退

个人未冻结的 `.agents/tmp/p4-prep-p*/…/Project`：P80 `build-ad63cws_` 副本 → `P80/modes.py`（已含 P79、P81、P82）→ `P94/wire.py` 全量 → 可选 `P107/wire.py` → `python -B -X utf8 .agents/plans/p4/prep/P109/wire.py <Project>`。也可用 `run_path(脚本路径)['apply'](project, undo=False)`。仅在试验程序集显式定义 `P109_SOLO_ORDERS` 才放行。原费不加其余符号，轻耗另加 `P94_LIGHT`。无定义为 P82 原配。反向先加 `--undo` 移除 P109，再退上游。遇疑似冻结目录、链接、缺依赖、重复安装或锚点冲突停止，保留本地差异，从同版另取干净副本。

- [六项差分](changes.sha256)：改 `SoloTrial/TrialGate`、`Adventure/SoloAbilities`、`SoloAbilityHud`、`Features/finale/HomecomingHud`，新增 [SoloTrial/SoloOrders.cs](Runtime/SoloOrders.cs) 和 meta。不会修改远征、协议、战斗表、奖励或存档。`TrialGate` 在单人留痕开核拍完成后，将入场三槽复制到本次 `BattleSimulation`；本人下一次新按才生效。早按、错槽、旧指令不缓存。重试保留已锁槽序，新契约重新挂接。复用 P81 的 `TrialCaster.Edge`、P39 原技能状态和事件、`SummonPact.ChoiceCost` 与 P94 费用，不另算伤害。
- `SoloAbility.Preview/Trial` 与 `SoloOrderHint.Live` 读实际可用性，显示改键、开核条件、本人反制、缺宠/蓝/目标、冷却、收回和不挡机关提示。起拍、错拍仍靠本人手击，倒流靠截令，折线、返照靠本人换位留印。没有把试验开关写入工程设置。

## 可复验结果

在项目根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P109/check.py`，追加 `--p107` 复验合编版。脚本复制所需源、逐项查输入，重新安装、编译和跑合成档后退包，对照留档；只有明确指定 `--record` 才重录本包证据。[输入](inputs.sha256) / [合编输入](with-p107/inputs.sha256) 包含 J30 `ca5f03dd…fa765c`、P80 `db4641b2…d24f0`、模式差分、编译响应、P13/P16/P82 夹具和费用层指纹。

| 叠加 | 个人目录 | 开发条件 C# 9 | 卸载核对 `.cs` 与 `.cs.meta` | 证据清单 SHA-256 |
|---|---|---:|---:|---|
| [P94](results.txt) | `run-3dh3w8c0` | 251 源 | 500 项字节一致 | [8485019fca98b2f844ee8b0dd4d67306e68d5f8de10fb26c42ad0f1ff0a2d157](evidence.sha256) |
| [P94 + P107](with-p107/results.txt) | `run-cvnrk4a4` | 252 源 | 502 项字节一致 | [81c046b89b3a2e089ddbec4bf6736af5be6988d7784ca204e3e596f467447fd8](with-p107/evidence.sha256) |

两副本均通过开发条件离线编译、.NET 8/C# 9 的关闭、原费、轻耗回放，各有既有 `M4Game` 三条未用字段 CS0169。缺末处锚点、重复安装和本地改动后卸载三项拒绝均未改源。

1. 关闭时原样运行 P82，双职业两门、原配和混配、回响及试炼逐槽失败重试，`matrix.csv` 和 `hud.txt` 与 P82 字节一致。
2. 开启后每种费用各 229 种召唤装配（含空槽）实际入场、1,832 组改键组合核原 ID，基础指令单通六段。双职原配通关；仅召狐后持续塞手令无法过起拍。逐槽实放另用六手令 × 三槽，各先停手失败一次再重试通关，比较局内指令序号、伙伴、拍号、消耗、冷却、命中、伤害及贡献，契约号必须变；每局开核时本人 4 拍、1 截、2 次换位，不确认结局不落档。
3. [原费回放](original.csv) / [轻耗回放](light.csv) 及 [原费文字](original-hud.txt) / [轻耗文字](light-hud.txt) 与 P107 合编版逐字节一致。齐驱实伤 42、落羽 36 拍后 66；折返 18 拍后去程 16，再按同槽回程 16，同指令同宠、不重复扣；踏垒 24 拍后 18，144 拍垒不挡首领脉冲。镇场配矿甲犰承伤 13，对照仅矿甲犰 26；回哨强化追令 40.5。另验无宠、背向、零蓝、同时按槽、受击取消、超时、失焦保留已付冷却、离开清场。零蓝边界单独用 `DrainTrialCaster()`，其余主回放走真实按键动作与 120 Hz 规则。

未验 Unity/Player、真机字体与真人手感、远征或实体双机、同版发布。HUD 是原方法的记录画布与矩形检查。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围以本页为分包交接。
