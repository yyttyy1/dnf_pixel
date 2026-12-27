# J57 · 四把短杖装备图标

2026-12-26 上海 · 可交独立合流。原生 [96×24 图条](Assets/Resources/P4/forge/staves.png) 与 [手持、装备、工坊对照](contacts.png)。图标按 J48 星钥轮廓重画，使用 J14 现有色板和 1 px 深色轮廓，四格均为 24×24、四边留白 1 px、全透明或全不透明。源稿见 [art.py](art.py)，对照图里的 J48 手持层和 J14 剑图只用于对比。

| G08 物品 ID | 名称 | 左上 x / y | J46 识别点 |
|---|---|---|---|
| `worn_staff` | 练习短杖 | 0 / 0 | 绿芯金星、短齿 |
| `watchman_staff` | 巡林短杖 | 24 / 0 | 双叶与开口金环 |
| `tempered_staff` | 暮铁杖 | 48 / 0 | 蓝晶银月、长叉 |
| `gatebreaker_staff` | 断门杖 | 72 / 0 | 赤晶、门冠与双环 |

**合流**：在含 J14、G08 的隔离工程副本根下执行 `git apply --no-index --whitespace=error D:/dnf/.agents/plans/p4/next/J57/J57.patch`，再把本包 `Assets/` 按相对路径增量复制（PNG 与 `.meta` 两件，Point、Clamp、无 mipmap、无压缩、不缩放 NPOT）。只将这三项纳入工程，参见 [应用后清单](changes.sha256) 和 [输入](inputs.sha256)。回退时反向应用补丁、撤回这两件新增资源，回到只展示短杖名称的行为。

[补丁](J57.patch) 只接 `ForgePage.cs` 的 `ForgeTile`，共用原工坊、来源和装备卡入口。用实际 `itemId`，不能用 G08 仍沿用的剑士 `recipe.id`；剑图及材料继续走 `ItemIcons.Tile`。四杖使用独立缓存，资源缺失或尺寸错误直接略过图标，仍由各页显示名称；未知 ID、卸下均不借其他图。无需变更物品表或存档。

**已验**：工程根执行 `python -B -u .agents/plans/p4/next/J57/check.py`。读取 G08 已验快照 `p4-g08/run-lg07hkf4`，复制源码到 `.agents/tmp/p4-j57/probe-knbf5ki3/` 测试。G08 和 J16 的 `ForgePage.cs` 同源；164 份 C# 源码与 Unity 程序集联编通过，仅既有 M4Game 三条未用字段警告。G08 的 386 条记录、等级和武器表逐字节一致。35 个图块各异，八把武器的轮廓均不同；G08、J46、J48 四杖对应一致。

[夹具](Probe.cs) 捕获实际 `ForgeTile` 方法体在替代绘制接口上的调用：两职业从真实目录各取 31 项，逐项核对 24/25/30/32/42/48/72/96 八档尺寸、纹理与 UV；缺失、误传原剑图集、错高、错宽四种情形，绘制剑图前后四杖均不绘图，六个空或未知 ID 亦不绘图。该验证不包含 Unity 导入、实际 GUI 帧或真人操作，合流后可切换角色打开装备卡、工坊和来源页核对。美术重建命令 `python -B .agents/plans/p4/next/J57/art.py`。

独占 J57 与临时 p4-j57；`D:/dnf` master@0ae590c，未合入共享工程或候选，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
