# J03 · 工坊指引 / v0.71（2026-12-26，上海）

**包内实现、基线与 G02/G01 局部联验通过，J07 整包、Unity 显示和真人操作待验。** 工作区 `D:/dnf`，HEAD `0ae590c`。仅读快照和指定文档；只写本包，未提交，未读写玩家档。

## 接入与回退

在独占工程副本依次应用 G02、G01，随后 `python .agents/plans/p4/next/J03/apply.py <J07候选工程根>`。脚本只写入两个新增 `Runtime/ForgeTrail*.cs` 至 `Assets/Campaign/Runtime/Features/forge/`，并按 `entry.patch`、`growth.patch` 的局部锚点修改 `Adventure/CampaignHud.cs`、`Features/forge/{ForgePage,ForgeBook}.cs`。不再手动复制 Runtime。遇缺失或重名锚点停止，先核上下文；原文件夹不受理。请由 J07 生成新增脚本的 meta。回退：从这一步前的候选还原上述三处局部改动，移除两个新增文件及对应 meta，或在新副本跳过 J03 重做后续合流。J03 无存档字段和交易写入。

- `FirstForgeReceipt` 仅在 `C1-01` 实战首胜提交后读取当场凭据，分固定与实际抽中两栏，随后指向铃庭公告栏与东北工坊。待结算、败退和无新奖励时保留旧消息。
- `CraftGuide` 标题右侧和 `DrawForge` 详情右下都有“留料与来源”，同用 900×450 只读页，可跳回原有工艺/装备页核对。切角色/退出清空钉选；写入成功后重建快照，去掉已制成或已持有的目标。只算当前工艺一次与其他未完成钉选各一次，升阶按玩家钉选的具体工序计，未自动追加前置成本。旧炉只从 `LegacyForge.TryQuote` 读本次拟扣；“另留”按配方原价估算，不把凭单算作库存。制作和穿戴分别查图纸/费用/等级和部位/持有资格。绳子列在页脚，只供修桥/修钟。
- `ForgeTrail.Sources` 按 `FirstClears.grants` 和 `optionalPool` 指向的非 guarantee 项分栏，已用机会不计剩余。`ChapterGate`、`ChapterGraph` 与首胜旗标/权益区分可出发、待解锁、勘察后补打和已领。后三章地区表只含 ID，沿用指南中文名称；房名、等级、道具、配方、数量和概率来自战役实表。当前每件物品来源不超过四行，扩表时由检查提示加分页。

## 可复验结果

输入 `.agents/tmp/p4-baseline-1226/source.zip`，核 `sources.sha256` 指纹 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8` 和每项解压文件哈希。执行以下命令，每次在包内 `.tmp/` 新建隔离副本，使用本机 Unity 2022.3 Mono C# 编译器与内存 `IProfileStore`；不启动 Unity/Player。

| 命令（从工程根执行） | 实测 |
|---|---|
| `python .agents/plans/p4/next/J03/verify.py` | 通过；基线 + J03 运行输入指纹 `77dcde1914290955f8da287ccd2476082fa61f717e10c488953acb594ee5dbfd` |
| `python .agents/plans/p4/next/J03/verify.py --growth` | 通过；G02 → G01 → J03 运行输入指纹 `555dcfc26695b7afb501476031a963c36e71d3bf8a8ce63cd7e2c906463ba1a2`。邻包更新后指纹会变。|
| `python .agents/plans/p4/next/J03/verify.py --candidate <J07候选工程根>` | 交主会话复验；直接读取已合流源码，不排除 HUD，不加测试桩，不写候选。|

冻结基线直接联编原有 `ShowBoss1/TickAtlas/ReloadRoster` 缺父页接线和三处颜色类型歧义；仅前两条命令跳过 `GateBellHud.cs`、`ForemanHud.cs`、`SummonHud.cs`，给 `TickAtlas` 和 `ReloadRoster` 添加调用即抛错的测试桩。实测有既有未赋值/未使用字段提示。指纹是配置和实际编入运行源码（含测试桩）的相对路径及哈希摘要，非整包指纹。

`Check.cs` 使用真实结算服务注入合成胜利事件。三路首胜均为 6 矿 / 5 木 / 1 绳及一次实抽，巡山交付 Lv.2 → 3，长剑可造，胸甲穿戴等级达标但图纸要 Lv.5；钉长剑、胸甲、战靴合计 6/5，长剑支付 2/1 后余 4/4。试算前后 `ProfileCodec.Encode` 和保存次数不变；锁写重试只扣一次。普通线碎石坡经验 120、留绳 1；桥/钟消耗各 1，勘察后 C1-02 可补打，C1-03 仍等前房；补打碎石坡经验 0、随机机会已用。14 配方 + 双升阶共 10 料，轨铜/盐/晶 9/6/9，盐为 2+4，领完不再推荐。错误绳配方不能钉、交易拒绝且绳仍在。G 联验额外通过旧炉全抵 2 矿 1 木、拟扣 0/0 与真实制作一致。

待验：J07 候选重编及键鼠点击、字号裁切、战报并排、退出重进与换角。未运行真人试玩。token 用量或压缩阈值不可读取，无法精确判断 90%；项目级交接由主会话统一处理。
