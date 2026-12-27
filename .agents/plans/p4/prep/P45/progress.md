# P45 · 百工灯会镇内委托与节景 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`。V14-Town 隔离预制完成，交 V14-Join。实接 P62 青棠、P63 两景，双职离线回放 **1,607 项断言通过**。仅写 P45 与 `.agents/tmp/p4-prep-p45/`，未提交。正式接收仍等 V13 → V14-Town / Route / Mask → V14-Join → V14。

## 接线

1. 在 `.agents/tmp/p4-v14-*/Project` 新副本上使用 [apply.py](apply.py) 的 `apply(project)`，只应用一次。前置 P57 的 `game.Sides` 三处版本已升 14、P56 摆渡牌、P46 含 P47 巡灯；已接线的包不要重贴。可选居民 Mod 按 P33 → P34 → 先放 P62 的 `P4/idle/06A.png` → P51 传入其可信摘要 → P45，P52 在 P45 之后。`apply` 检查锚点及重复资源，返回写入路径与字节。
2. [LanternBoard.cs](Runtime/Features/lanternTown/LanternBoard.cs) 经 `CampaignTown` 和 `CampaignHud` 在原公告栏开放严砧与青棠的委托，沿用 `EchoLedger.Open`。顺序只预选候钟埠摆渡牌，不传送；可直接去牌边改选。P46 用 `ReadLanternOrder` 和 `FinishLantern` 两个钩子读顺序、交同局结算。[LanternTown.cs](Runtime/Features/lanternTown/LanternTown.cs) 仅首胜经 P57 解锁，选景确认走 `Choose`；关灯、铜叶、纸鸢与 06B、06A 分别可换。失败恢复已存画面，再确认重试原选择；跨角色按当前 `SideStore` 和角色 ID 重建状态。
3. [LanternView.cs](Runtime/Features/lanternTown/LanternView.cs) 与 `TownCanvas`、`ResidentStreet` 复用原地标、居民脚点和时钟。章饰、隐藏层后贴 P63 的 `TownV02/Festival/copper_leaf` 或 `paper_kite`，在居民之前绘制。06A 沿用 06B 导入参数，守卫仍为 `guard`。缺节装回 06B，缺灯饰回原街景，不改选景档。

## 复验与证据

仓库根执行 `python -B -X utf8 .agents/plans/p4/prep/P45/verify.py --mods`，需 Python / Pillow、Git、.NET 8、J26 本机离线编译引用和 J07 回放夹具。每次在私有目录新建 `town-*`。[输入清单](inputs.sha256) 共 66 项，路径相对 `.agents/`，摘要 `7896b93c10a55df1e055c664f1709fd08067e0e8c03ae0502f982fd260c86201`。J26 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，取 625 项逐份核对。P30 补丁只在临时副本对齐 J26 的 `ShowHomecoming`。

- 本次 `town-hyafhsn_`：[规则日志](../../../../tmp/p4-prep-p45/town-hyafhsn_/rules.log) · [离线合成实图](../../../../tmp/p4-prep-p45/town-hyafhsn_/preview.png) · [18 项接线输出](../../../../tmp/p4-prep-p45/town-hyafhsn_/P45.sha256)。输出清单摘要 `b8daabbe284cb8f0634cb8d5f9eaf66e14fdcead54731a50d11641cf2f38d0fa`。C# 9 普通 202 源、带 P33/P34/P51 214 源编译通过，各仅原 `M4Game` 三处 CS0169。拒绝重复应用，回放前后接线输出字节不变。
- P62 1536×64、P63 两张 1536×864 全部 RGBA，Alpha 范围 0–255，摘要与 P62 交付及 P63 索引一致。按三次公告栏绘制记录取实际 UV 合成并查看南门、公告栏：原貌常装、铜叶节装、纸鸢节装可辨。两职在桥路各查六居民 × 24 帧的脚点、相位、层序、点击及头像。缺图、错尺寸 06A 回 06B；缺铜叶时仍显示 06A，纸鸢可用。
- [回放](Cases.cs.in) 覆盖双职 × 两序 × 守住、夺回、开罩 12 局，三收尾分别用未选、桥、钟路；另查双职 × 三路 × 三尾页 × 三景 54 组，原章饰与剧情灯状态保持。含跳过夜航、未接委托直接出发、举灯写锁与同局重试、错局拒绝、重复结算、取消和选景写锁、重读、工坊及南门通行，另走一次救援和三处补遗至完整尾页。同一名册从铜叶节装剑士切新召唤师，后者未解锁、关灯、06B；切回剑士恢复铜叶和 06A，原档逐字节一致。

普通副本使用合成档和 J43 离线录制器，主角绘制及 P46 出战角色美术为测试边界。带 Mod 副本仅合编；实际 Mod 启停、P52、正式同版合流、Unity / Player、真人与实体双机均未验。回退弃用合流副本，取冻结 V13 和 P57 完整迁前档副本（含原航灯），保留新版档。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界在此交接。
