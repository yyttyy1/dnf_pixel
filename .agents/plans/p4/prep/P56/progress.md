# P56 · 候钟埠摆渡牌 · 2026-12-26

V13-Join 预制交件已通过离线验证。仅写 `.agents/plans/p4/prep/P56/`、`.agents/tmp/p4-prep-p56/`。根工程、J26、J43 及上下游包只读，未提交。P42、45、46、48、49 已收到接口。

## 行为与接入

- `Runtime/FerryContract.cs` 是唯一公共契约，命名空间 `DnfPixel.Adventure`。`ferry_board` 位于 `bell_quay` 原生像素 `(408,164)`，牌名下方甲板有指向实际脚点的标记。复用原 Flood 连通分量、`EchoLedger.Open` 的双职 50 级与三项深庭凭证，严格距离 `<32` 且逐格通视；不占用 `QuayMap` 门索引。原六个站点（五门和回镇阵）、路标图集、掩码和存档不变。无图注册或牌断路时，板上行程关闭，五门与回镇原样可用。
- 交互打开单一列表，上下选图、左右选模式，交互二次确认，暂停键取消。鼠标先选项再点确认。打开、确认、切图、返程经原 `BlockTravelInput`、`TravelFence` 清缓存等松键；确认复查近身与准入。`TravelOpen` 包含列表及行程，防冒险册等捷径；`MapId` 随行程，留存上次埠图。工厂为空、异常、错图均停在牌边，规则/绘制异常回埠。正常 `Quay` 落 `(320,224)` 朝北，`Town` 落 `(782,602)` 朝西；镇图失效仍可在埠内重试。
- 在 V12 冻结版的**新隔离副本**（如 `.agents/tmp/p4-v13-join/Project`）执行 `python -B .agents/plans/p4/prep/P56/apply.py .agents/tmp/p4-v13-join/Project`。也可用 `runpy.run_path(str(P56/'apply.py'))['apply'](project)`，返回本次写入路径。脚本做锚点数量、重复挂接及私有文件检查；复制 4 份源码及稳定 meta，改 `Adventure/QuayWalk.cs`、`WorldDriver.cs`、`QuayTravel.cs`、`QuayCanvas.cs`、`QuayHud.cs`、`CampaignHud.cs`、`M4Game.cs`。J44 `QuayWorld.cs` 在场时，原 `Party` 非空禁止本地单人牌。版本变化导致锚点不唯一即停，须 Join 在对应版本重新比对。
- 按 `links.csv`，只装一次 P56。v1.3 由 P42 在 `M4Game` partial 实现 `RegisterMist()`，v1.4 P46 实现 `RegisterLantern()`、P45 实现 `ReadLanternOrder(ref bool kiteFirst)`，v1.5 P48 实现 `RegisterMirror()`。各包用 `world.Ferries.Register(FerryBoard.Mist / Lantern / Mirror, trip => new ...Visit(...))`，一次只传一个 ID。按雾渡、巡灯、双影固定顺序列出已注册地图。`FerryTrip.KiteFirst` 选首站；`Mode=Practice` 时 `PracticePart=0/1/2` 为留位、折返、破屏。`Step(ms)` 在单次 `keys.Poll()` 后执行，`Draw()` 使用 1280×720 的 OnGUI 区域，`Dispose()` 回收本次行程；`FerryExit` 为 `Stay/Quay/Town`。纪念由 P57 及各玩法处理。
- P49 仅复用公共契约：`CanTouch(x,y,walkmask)` 检几何，`CanBoard(trip,paired,mirrorVerified)` 检分流。双人只认已验证的 `mirror_hall` 完整演武，默认关；`ReturnSeatX(0/1)` 给 296/344，Y=224。独立房握手、每席确认、提交、重连由 P49 负责，不从本机单人列表开双人局。

## 复验与实测边界

根目录使用 Python 3、.NET 8 和 J26 原 C# 9 编译引用；只运行编译器与离线合成档。`inputs.sha256` 相对于 `.agents/`、`linked.sha256` 相对于 `prep/`，分别锁 J26/回放输入和本次三图联测源。`linked.py` 如发现同伴修订会标明并另存实际指纹，须按实际源复判。

1. `python -X utf8 -B .agents/plans/p4/prep/P56/verify.py`：J26 输入 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。15 路径覆盖后清单 `0183b722c2a1dc704285075c43c452b91ba895757d70ee63e4224421264b793d`，186 个 C# 源通过。J43 双职全套 + P56 共 **1,406 项断言**。三落点 × 六站双向，严格边界、墙角遮挡、断路、四条件缺失、错图与加载异常、重试、长按/失焦/改键、原五门及返镇均通过。双职 × 未修/桥/钟 × 七选项 **42 次** 实际输入路由 + 测试 `IFerryVisit` 往返，存档字节不变。重复接入拒绝，回滚后全树和上游均与原摘要一致。证据 `.agents/tmp/p4-prep-p56/quay-2xxbv_me/`，`rules.log` SHA-256 `51411f6e6220523f5ec6eb982b5e1dca5c3c6cdad32749355e0e0cbfe354a5b9`。
2. `python -X utf8 -B .agents/plans/p4/prep/P56/linked.py`：J26 + P56 + P42/P46/P48 真实规则、P48 `MirrorVisit`、P57 `SideKeepsakes` 共 194 源联编通过；两次全量编译仅原 J26 三个 CS0169。用测试入口实际跑 P42 两张掩码加载与返埠、P46 两序首灯点亮后撤离、P48 完整与三段模式首拍。证据 `.agents/tmp/p4-prep-p56/linked-ys3gmh6d/`。此项不运行 P48 图层，不含 P42/P46 正式战斗及奖励。复用 J26 底图与状态层离线核对牌位，非 Unity 截图。

回退：丢弃隔离副本，从原冻结版重接；`verify.py` 已实际反向还原 7 份原文件并移除 8 份新文件，逐项复核原摘要。无进度迁移或补偿。v1.3–1.5 各 Join 仍须按前置冻结版重放全流程，缺 J44 同版、三图全部实装同版、真实双机、Unity/Player、真人与发布验收。token 用量或压缩阈值不可读取，无法精确判断 90%。
