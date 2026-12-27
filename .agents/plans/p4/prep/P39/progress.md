# P39 · 契灵手令 · 2026-12-26 上海

交 `V12-Order` 的隔离预制。`D:/dnf`，`master`，本包仅写 `.agents/plans/p4/prep/P39/` 和 `.agents/tmp/p4-prep-p39/`。已在 J26 与 P38 副本实接，未改根工程、上游或存档，未提交。正式合流仍以 `V11 → V12-Order/Book/Range → V12-Join → V12` 为准，见 [依赖表](../../journey/future/links.csv)。

## 交付与接入

- [接口表](interface.md)、[时序与判定](Runtime/OrderState.cs)、[战斗适配](Runtime/OrderBattle.cs)、[逐敌事件](Runtime/OrderEvent.cs) 均为 C# 9。以新鲜的 `.agents/tmp/` 个人 `Project` 实体副本为参数运行 `python -B -X utf8 .agents/plans/p4/prep/P39/wire.py <Project路径>`，或 `runpy.run_path(str(p39/'wire.py'))['apply'](project)`。脚本拒绝 J26 原件、重复安装和不匹配锚点；只在个人副本执行。P38 的原件和其他包候选同样只读，调用者先复制。
- [wire.py](wire.py) 在 `Assets/Campaign/Runtime` 的 `Combat/SummonPact.cs` 末尾追加选项索引 4、5，绑定本局计时与清理；`Combat/SummonBattle.cs` 接新按键、可用性、回哨和护垒；`Combat/BattleSimulation.cs` 接受击与换局；`Progression/SummonGear.cs` 允许两个新指令进入原有装备账本。同步把 `Runtime/*.cs` 及 `.meta` 放到该副本 `Combat/`。原有 `SummonGrowth.Project` 自动加入两条 command，无技能段或护石白名单。按原装配槽顺序处理同拍输入，玩家按同一技能 ID 回收，续约仍在伙伴键 36 拍触发。
- 折返按下时固定朝向和去程起点，横向最多 200，纵深 ±32，18 拍后抵达。收回窗口为指令年龄 `[18,138)`，二按从落点打向当时主人脚点；无二按只归队。两程各 16 基础伤害，整令 20 MP、600 拍基础冷却。受击或回哨取消。踏垒锁定前方 80，24 拍造成一次 18 基础伤害，护垒窗口 `[24,168)`，只挡一次正面普通飞石；整令 24 MP、960 拍基础冷却。两令均沿用战斗攻击与冷却倍率。缺宠、冷却、蓝不足不扣，受理后挥空仍扣。伙伴编号变更或消失即清，续约同实例可接续。
- 同程按敌实例去重，逐敌实扣送 `OrderSignal`，装备仅收到一次合计命中，击杀仍由 `DamageEnemy` 给主人。原指令序号跨后续操作保留。P40 技能页、P41 桩阵、P50 回放、P55 兼容、P60 动作已收到接口；P70 未能直接联系，已将接口路径交龙转发。声音按 `RunId + CommandSequence + Phase` 去重。

## 实测与复验

工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P39/check.py`。按 [输入摘要](inputs.sha256) 逐项核对，复制必要源码、战役 JSON，复用 G08 编译入口，C# 9 / .NET 8 离线运行 [Check.cs](Check.cs)，比对 [checks.txt](checks.txt)、[replay.csv](replay.csv) 和 [清单](evidence.sha256)。`--record` 只用于主动更新本包证据。脚本每次新建独立临时目录。

| 输入 | candidate.sha256 的 SHA-256 | 接线后源码数 | 断言 |
|---|---|---:|---:|
| J26 | `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` | 186 | 159 通过 |
| P38 | `7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b` | 200 | 159 通过 |

两副本输出相同，`evidence.sha256` 摘要 `4ed06b739aaf987de6421cf519aa1f792d50177a147a04ab23f7c01cc1cb4ba5`。仅见原 `M4Game.cs` 三条未用字段警告。实测双向、贴边和垂直、斜线换位、一次支付后空蓝回收、同敌重复碰撞、去程群击 32 和回程残血实扣 21、双击杀归属、不返追令冷却与不打断、首领机关和背击穿垒、挡一次不触发精拦或回蓝、九种清理情形各测前摇和生效后、35/36 拍续约及停手无伤。重试恢复新局 MP 和冷却；失焦解约并保留实扣与冷却。每副本 165 拍 × 4 条本地输入重放，比较有无清空输入缓存及反复只读查询，有无二按各自同序；不补按时第 140 拍过期。跨局先映射本地 `RunId`，不当成网络席号。

## 边界与回退

未做正式冻结版验收、真实联网断线恢复、实体双机、Unity/Player 或真人手感。演武、正式团本和回响须在 `V12-Join` 按支持能力决定是否接入；本包不授予这些玩法通行。失败弃本次临时副本，恢复上版冻结候选与迁前档，按同一指纹重建；不要在旧副本上反复贴接线。token 用量或压缩阈值不可读取，无法精确判断 90%；本记录仅为 P39 独占区交接。
