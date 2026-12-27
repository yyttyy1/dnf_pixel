# P71 · 护石工坊 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`。供 J37 参考的离线交互样机。**双职正式池均为空，授权数 0**。只在 `P71/` 与 `.agents/tmp/p4-prep-p71/` 写入；未接角色、存档、实装技能、掉落、转换提交或网络。未提交。

[正式池关闭](closed.png) · [两套试配](practice.png) · [战中重连](locked.png) · [逐项记录](trace.tsv) · [输入指纹](inputs.sha256)

## 打开与复验

在工程根执行 `python -B -X utf8 .agents/plans/p4/prep/P71/run.py --show` 打开交互窗口。省去 `--show` 只做无窗口检查。需 Windows、Python 3、.NET 8 SDK 与 Windows Desktop 运行库、J26 本地候选、P29、P54。脚本先锁定清单及实际所用文件，复制到私有 `run-*`，再离线编译。默认逐字核对指纹与轨迹；审核变化后才用 `--write` 更新本包证据。

- 「查看兼容」选职业、招式，点「核对条件」循环查看 44 级已装、未到级、未学、已学未装。刃风中段仍为提案。两个职业的技能列表只来自 P29，新招仅作未开放提示，技能栏和护石槽各自独立。
- 「样品试配」选 01、03、04 依次点甲的三格，选 02、03 点乙的两格。01、02 和 05 同纹，单预设内互斥，03 可跨预设共用。点「卸下模式」再点槽位可清空。选中样品直接显示拆解、兑换 1:1 预览，余额和物品不变。
- 「模拟进本」→「出招」→「乙 · 切换」被拒；收招后再切，推进 1 秒并模拟重连，仍剩 29 秒，已释放招式仍取预设甲。手动推进时间；返镇才解锁编辑。切换职业或回到兼容页不会重置该职业演练；关闭窗口丢弃样品状态。

## 已验

1. [run.py](run.py) 锁 J26 `candidate.sha256` 为 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。五张战役表与 P29 逐项比对剑士 8 招 24 段的等级、消耗、冷却、载体、时长、事件数及白名单；`FirstStone.json` 仅对应刃风 `wave`。P29 的 13 条召唤指令均无段、无字段白名单。未重跑 P29 战斗模拟。
2. [Check.cs](Check.cs) 以 C# 9 编译 [Runtime/StoneDesk.cs](Runtime/StoneDesk.cs)、[P54 Conversion.cs](../P54/Runtime/Conversion.cs) 和 [Panel.cs](Panel.cs)，实跑 **164 项或组**。两职各取 125 个拒绝 ID（P29 技能、段、装备、效果、操作、首枚、四个新增招式、材料及未知项），在正式空池与试配池分别试装及兑换。验证同技能异件、同件重复、错职、过时替换、三槽全满、清空、当前装备与备用引用、无砂、溢出、战中两套锁定、动作中拒切、3599/3600 拍边界与快照恢复前后逐步一致。
3. 隐藏 WinForms 按钮事件回放覆盖条件、槽位、冲突、切换、换职、重连、卸下；三张图为控件按实际位置离屏渲染，已查看。`run-4pxrs_up` 取证、默认 `run-mlypj1x9` 复验通过，14 项输入清单摘要 `a14dd8907d184123998285882d98cf3fe3ce1149a36f16b9c0fbd8d11dee69d5`，轨迹 `f5ae831d33cab036c045123f32c9ba4bd1c61d7b19484a51ba4674881abf5e53`。

## 给 J37

- 实例接线见 `run.py:stage/launch` 与 `Panel.cs:Rows/Inventory/Room`。`DnfPixel.P71.StoneDesk.Inspect(job)` 不接受外部许可，`Rehearse(job)` 只用于样品；P29 的 A/A2 及对称 C/C2 映射同一虚构技能，额外第三种纹样只为填满三个槽，未扩 P54 产出池。`TrySet(preset, slot, expected, next)` 使用从 0 开始的下标和实例 ID，空槽传 null。`Conversions()` 每步向 P54 传当前装备及全部预设引用，`PreviewSalvage` 取实例、`PreviewRedeem` 取种类。`SetRoom/SetAction/TrySwitch/Advance` 只改试配副本，不接战斗。`Snapshot()` 是内存副本，不能替代权威重连协议。
- J35 后 J36、G13 并行，再在 V15 同版经 D1-Check 复核后才到 J37。正式接线须另按角色重建许可与库存，使用权威收招、时钟、动作归属和原子持档；不得把 WinForms、虚构样品或观察标签当授权。未验证 Unity、Player、实体双机、真实重连、真人操作、HP/MP/CD/命中凭据或发布。回退关闭窗口、停用此包即可，原候选未改。

token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占区阶段交接。
