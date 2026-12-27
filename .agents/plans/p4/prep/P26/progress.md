# P26 · v1.1 C3-3 迟归渡口 / 引潮贝

2026-12-26 上海，`D:/dnf`，开发包已交 P28。仅本包和 `.agents/tmp/p4-prep-p26/`；合成战斗，未启动 Unity、Player、正式入口或读写玩家资料。未提交。目标是玩家手动可选战，胜负不改变主线权益。

[图鉴](Review/codex.png) · [静音回放](Review/tide.gif) · [合壳和截断对照](Review/timing.png) · [剪影](Review/silhouettes.png) · [动作图](Art/elite3.png) · [规则](Runtime/Elite3.cs) · [输入及输出 SHA-256](review.sha256)

## 交付与合入

1. 依赖锁版 J23 `candidate.sha256` = `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`，真实 Combat、Campaign.json，复用 G08 编译入口及 P28 `HuntBattle.cs` `a558af46…`、`HuntFrame.cs` `65476071…`。清单文件名相对 `.agents/`，P28 仍在开发，复验以当次 `inputs.sha256` 为准。J23 原裂谷场地图只用于离线审图。
2. P28 统一合编 `Runtime/Elite3.cs` → `Assets/Campaign/Runtime/SideHunts/P26/`；`Art/elite3.png` → `Assets/Resources/P4/SideHunts/elite3.png`，由 P28 生成 `.meta`。只接这两个文件，不把审图、源码工具和验证放入玩家包。`new DnfPixel.SideHunts.Elite3()` 实现 `IElite`。新战局各建一个实例，`HuntBattle` 管理重试；`Name/Guide` 与 `Pose` 为图鉴同源数据。图集 1024×768 RGBA，8 列 6 行，按 `Pose` 从左上零基取 128²，脚点 (64,116)，默认朝左，32 PPU，Point、无压缩、NPOT 保留原尺寸。
3. C1 后再由 P28 / V11 按四精英公共约定合流。`ferry_pier` 仅水路重开且 `TownRumors.Chapter(3).Done` 后可回访挑战；P28 管入口、退出、纪念和存盘。P26 不创建入口、档案字段或报酬。正式合版前回退只需弃隔离副本；已演练合包需整体回退 P28 增量或先拔掉第三章注册、资源引用再移除上述文件。不删旧档和传闻。

## 读招及账本

固定 120 Hz，520 HP，锚点 (472,500)。1–90 抬壳，91、139、187 在水带（半宽 228、半深 42）内分别最多抽 12 MP；上下走出或处于星隙移无敌拍可免抽。`target` 水带用三枚菱形示进度，计量取 `Drain` 实际返回。91–252 珠亮时，仅当前职业破势 / 铃鸮截令实际打断命中才退池，玩家先手，同拍截断取消该次抽取。返还前清池，`Refund` 封顶，提示只报实际到账；技能消耗、普攻和手击回蓝各自结算。截断后 180 拍追击，伤害 ×1.5，取消本浪后重新起势。

253–336 合壳锁浪，`danger` 取足点周围半宽 126、半深 32，以战场边缘裁切，同一矩形提示及判定，锁后不跟人。337 仅结算一次，命中原伤 `30 + 池量/3`，沿用原格挡、护阵和减伤；池失效，零蓝也能步行脱身。360 后退潮，432 后新周期。退避由 P28 停止推进并清提示，重进与重试都经 `Reset` 清池。

## 已验证

根目录 `python -B .agents/plans/p4/prep/P26/verify.py`，需 Python、Pillow、Windows 微软雅黑、.NET 8 和 P28 工具链；只跑战斗用 `python -B .agents/plans/p4/prep/P28/run.py P26`。原画像素按 [分件计划](Source/DECISIONS.md) 自绘，重出原图 `python -B .agents/plans/p4/prep/P26/Source/shell.py`。静音对照由两份战斗轨迹驱动，标记「你」表示脚点。未用 Unity 抓图。

最终本机 `.agents/tmp/p4-prep-p26/hunt-jrhgu4sq/` 下 `run.log`、`wave.csv`、`intercept.csv`、`review.sha256`。`P26 PASS: 134 assertions`。双职不动均 1201 拍失利，重试后向右 50 拍，剑士第 167 拍发破势 / 召唤师第 208 拍发截令，均 208 命中；初值 100，三次共抽 36，技能耗 25，返 36，余额 75。之后以 `CombatCommand` 普攻或手击、纵移，分别于 4423 / 3089 拍胜，剩 100 HP，48 / 96 MP。另验战中退避再访、早断/同拍/末拍/超时、两轮独立返还、逆向空挥、半蓝、零蓝、上下岸及锁后走位，7.25 MP 实抽、仅余 2 空位时实退并显示 2。独立资源恢复及缩短冷却属于边界注入，通关回放不改数值。双路 864 拍覆盖 48 姿势，48 帧像素各异、29 种不透明色、脚底同线、无切边，3.6 秒 GIF 共 75 段停留。

真实普攻/手击无专属返还；挑星、远岫、普通硬直按 `HuntHit` 模拟来源做反例，P23 真实招式由 P28 联编验证。尚待同版原址、纪念、换席、P23、Unity 读图与真人读招和数值验收。token 用量或压缩阈值不可读取，无法精确判断 90%；按派工边界只在本包留记录。
