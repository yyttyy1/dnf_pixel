# P10 · 剑士三渡与四招解锁技 → J51

2026-12-26 上海，D:/dnf，master@0ae590c。预制完毕，87/87 键可重组，无法重构的帧：无。限本包；未改候选、玩家档或正式项目，未运行 Unity/Player，未提交。J23、J50 满足后由 J51 核同版接入。

看 [原寸 87 帧](poses.png)、[双向触点含 FX](contacts.png)、[4× 双握、转刃、单握与空手](grips.png)。[index.json](index.json) 的 `frames` 和相对路径沿用 J47，[palette.json](palette.json) 独立按 J55 的 `swordsman` 结构生成，[view.py](view.py) 是可运行合成参考。只读输入：J46 `anchors.jsonl`、J47/X 与 `blades.py`、J55 色阶、B1-recovery/H7/8/9、H11 袖、H5 表情遮罩、原 `mobility/art.py`、J14 画稿和 `.agents/tmp/p4-j16/Project/` 的 hero、motions、事件配置和对照图。原稿导出入口未执行。

## 坐标、图层和时序

- 按 `key` 唯一取样。人物层统一透明 RGBA 256×192、32 PPU，左上原点，战斗脚点 `[128,180]`。`ground` / `pivot` 是 J47 美术元数据。`source` 原样保留 J46 各键和锚；人物坐标＝原坐标＋`sourceOffset`，三渡 `[0,0]`，J14 `[28,2]`。J14 不缩放、不另造 heel/ball，`feet.root` 是共同脚点，`gripOff=null`，`gesture` 为远侧手，只随身体，不加入持柄遮挡。`weapons[visual].tip` 是新剑尖，帧顶层 `tip` 是原参考剑尖。左向以脚点统一镜像一次：每层像素 `x'=2*foot.x-1-x`；J14 效果原画布非居中，不能单独在格内翻转或裁掉远端光。
- 三渡 `cut/{1..3}/{0..7}` 各 8 格，按原 `Crossing/CrossingTick`，`firstTick..lastTick` 闭区间，120 Hz。1/2 渡第 27 tick、3 渡第 36 tick 已退出 Traversing；可见 26/26/35 tick。`ms/holdMs` 仅供预览，原 H8/H7/H9 的采样毫秒不是施放时钟。命中才由规则停 2/2/5 tick，不额外停。风底 `fx.back` → 残影 → J47 人物；只在 `fx.ghost` 非空的 12 格，取同一快照合成人物 alpha，乘 46/255，套指定 RGB，本地偏移 `[-25,0]`。借风光环仍沿用独立 `P4/mobility/wind`、`ElapsedMs/50%8`、地/空第 0/3 行，勿双画。
- J14 12 段 63 格，按 `skill/segment` 的 `Motion.FrameAt(ActionProgress)` 得 `slot=0..62`；`ms` 是段内，`actionMs` 是全招，`hitstopMs` 是事件配置参考，渲染不自行顿帧。FX 原画幅 336×186、脚点 `[100,178]`。`fx.back → body → sleeves[look].back → fx.front → tipLight → weapon → sleeves[look].front → hands → fx.overHands`，空引用跳过。14 格 `tipLight` 按新旧剑尖差平移，扣除不平移的 `tipOcclusion` 白色头部遮挡蒙版，空手禁用此光；其余技能光位置不变。4 格 `overHands` 保留掠过指节的光。三渡无这些附加前光，`weaponBehind=true` 时整剑置于 body 前绘制、藏于身体之后。
- 六肤色先对人物源层使用 `P10/` + 图层路径查 `masks.swordsman`，连续 `[起点,长度]` 对，起点 `y*256+x`，只按 `maps.swordsman[色号]` 精确替色；不对武器和特效换色。J55 原包未合并新路径，J51 须同时合并路径与色表。J49 原包的剑士键转换只覆盖 i/X，不能直接把此索引喂给旧转换器。

## 验收与待办

在工程根运行（Python 3.13.2、Pillow 13.0.0）：

```powershell
python -B .agents/plans/p4/prep/P10/build.py
python -B .agents/plans/p4/prep/P10/verify.py
python -B .agents/plans/p4/prep/P10/preview.py
```

[实测记录](verification.json)：871 张人物及武器 PNG（含共用空手），115 张独立 FX/遮罩；87×2 袖×5 武器×2 朝向共 1,740 次离线合成，握点落在柄上，镜像一致，348 张武器片连通且不低于脚线，174 套卸剑还原。回装旧武器并按旧掌缘遮挡比对 J16 双袖 174 格 RGBA 完全一致。522 条皮肤路径、119,677 个蒙版像素，5 套非原色逐层验证仅变蒙版。三渡逐可见 tick、四招逐段内毫秒复核；旋风 210/390、招架 100、天落 440、刃风 260/420/580 ms 均对齐。

遮挡例外：`cut/2/2`（H7 205 ms）双握同点，暮铁长剑完全藏在身体后，双袖均与空手同图；`cut/2/6`（350 ms）护手压两手，`cut/2/7`（420 ms）只露副握。保留 J47 原分件，不补假手。J51 仍须实机核跨动作与中断清除、借风/空中重试、换房和两席位快照、停帧、性能及炉阶饰纹；本包没有新增战斗逻辑或强化层。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本包交接。
