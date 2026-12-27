# P09 · 剑士基础战斗分层预制 · 2026-12-26 上海

**160 个有效帧键已出图并通过离线回读，供 J51 接入。** [原格换装](preview.png) · [握点 4×](grip.png) · [六档肤色](skin.png) · [蓄势、命中与撤光](phases.png) · [校验结果](verification.json)

## 接口

- [index.json](index.json) 与 `index.js → window.P09` 同内容。原有字段沿用 J47。主键 `swordsman/hero/{clip}/{ms}`，路径相对 P09。256×192、32 PPU，左上像素，战斗脚点 `ground = foot = [128,180]`，画布 `pivot = [128,192]`。朝左在相同画布镜像一次 `x′=255−x`。H5、H6 只有双脚掌锚，不虚填脚跟。H5 的第二控制点不作副握，只有 A/S/D 是双握。
- 同一 `frame` 上选 `s = sleeves[base|sleeve]` 和 `w = weapons[装备视觉 ID|none]`。顺序 `w.fx.back → body → s.back → w.image → s.front → hands → w.fx.front`。全包 `weaponBehind=false`，前指盖柄。所有层完整同框；共用空白 `parts/none.png`。`none` 没有剑、柄和剑光，D 只保留随手移动的空手防御弧。读取分层时关掉原整图和旧 F1，避免双画。光层须保留连续 Alpha；角色层为二值 Alpha。
- [palette.json](palette.json) 独立遵循 J55，`masks.swordsman['P09/'+rel]` 是连续的 `[起点,长度,…]`，起点 `256*y+x`。先在 body、hands、前后袖原图上按 `maps.swordsman[tone]` 换色，再叠加及镜像；剑与光不染色。离线可另载 `palette.js`，调用 `window.P09Skin.apply(imageData,'swordsman',tone,'P09/'+rel)`，不覆盖 J55。
- [aliases.json](aliases.json) 对应 `BattleHeroPose.Sample` 与 `SampleTrial` 的共用键、倒地、通关、跳跃阶段和 A/S/D 段。沿用原取样时钟，在同一 clip 取不晚于目标时间的最后一张。每一帧照索引引用实际图，不能按帧名推路径：D/270 与 D/310 共用身体、双袖、手和四剑，盾光在 310 ms 单独撤除。技能命中顿帧为条件元数据，不加入普通时长。

| 动作 | 有效键 | 原时长 ms | 备注 |
|---|---:|---:|---|
| idle / walk / run | 6 / 24 / 14 | 1680 / 1200 / 420 | 待机按战斗专用缩放；移动不额外位移 |
| jump / hurt | 35 / 10 | 700 / 360 | 起落 0–560、落地衔接 560–700；倒地取 hurt/110 |
| A / S / D | 25 / 29 / 17 | 380 / 600 / 410 | A 128.5 命中另停 55，S 343 另停 90；D 150 转普通防御，310 撤盾 |

## 来源与复现

`source.py` 只读项目原创 `.agents/art/swordsman/2026-12-25/` 的 motion-v06、outfit-motion-v01、H5/6/8/9/10 源动作、B1-recovery 与 H11。非待机先从原始画序取完整人体和末次压柄手指，再套 H11 袖。H8 起势只读 J47 x300 已有手指。待机复用 J53 在 I1 修复膝靴后的分层和四剑，按 `p4/hero/build.py` 从 256×192 最近邻变为 308×230 后裁掉左 26、上 36，同步变换蒙版。`steel.py` 依 J46 轴、J47 绳柄与护手稿，按原格分别画旧制缺口、巡林叶锋、暮铁薄弧与断门厚脊。实际剑长见各 `w.tip`，原基准 `tip` 不充当判定。

`skin.py` 待机用 J55/J53 蒙版，其余用 B1 皮肤色阶扣除原表情。`light.py` 调用项目 F1 的 `light.mjs` 与 pixelfx 核心，按各剑尖重算前后光；S 保留 H9 每毫秒轨迹，仅插值换剑后的端点差。前光保护两套袖和无剑体并集，避免原剑挡住的头发或膝盖在换短刃后被照穿。沿用 PixelCore 的原格、色簇、轮廓、层序、步相和关节核查方法，保留项目既有透明逐帧格式。

在本目录用 Python 3.13、Pillow 13、Node 运行：

```powershell
python -B -X utf8 build.py
python -B -X utf8 verify.py
python -B -X utf8 preview.py
```

`build.py` 依赖上列工程原创源及 `p4/next/J46、J47、J53、J55`，运行时图片和索引仅引用本包。`verify.py` 也读 `p4/hero/Resources/P4/hero/poses.json`，调用 `check.mjs` 在 Node VM 对照两个 JS 与 JSON。

## 已验与边界

实跑：1,232 张身体/武器图、282 张光图，160 键 × 2 袖 × 5 装备 × 2 向 = 3,200 组。全部 1,600 对逐层镜像与整图翻转逐像素相等；每帧关光后 10 种组合各异。154 个非待机回放原剑均等于原画，6 个待机核 J53；320 个无剑体复原，换剑差异限在新剑内且不覆盖压柄手。231 处手掌锚、640 张连通剑、2,844 个武器轴点及镜像通过；前光与两袖无剑体交叠为零，所有素材边缘留空。612 个图层掩码、3,672 次 JS 掩码与色阶检查通过，真实原图逐层检查换色与透明度。四张预览已核看。`verification.json` 留各键摘要和组合 RGBA 摘要。

空手沿用战斗握拳姿势。仅基础战斗八段；X 仍取 J47。城镇、三渡、J14、强化装饰、装备快照、逻辑逐 tick、终局实机和角色渲染性能归合流验收。本包未接 J51，未运行 Unity/Player，未读写玩家档，未修改候选、共享文件或其他包，未提交 Git。工作目录 `D:/dnf`，分支 `master`。仅写 `prep/P09/` 与 `.agents/tmp/p4-prep-p09/`。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占写入范围在本包交接。
