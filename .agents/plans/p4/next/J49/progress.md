# J49 · 同帧角色分层（交 J23）

已交独立包，未接战役。根工程、J16 和其他工作包没有写入；无 Unity Editor、Player 启动或实机画面结论。源码：[LayeredHeroSprites.cs](Assets/Campaign/Runtime/Features/j49/LayeredHeroSprites.cs)。

## 重建和验证

在 `D:/dnf` 用本机 Python + Pillow：

```powershell
python -B .agents/plans/p4/next/J49/pack.py
python -B .agents/plans/p4/next/J49/check.py
```

两条命令独立运行；`check.py` 已含打包。`pack.py` 还可用 `--only swordsman` 或 `--only summoner`。每次新建 `.agents/tmp/p4-j49/pack-*/`，仅生成临时覆盖包。接入方取控制台 `Overlay:` 指向的 **`Assets/`** 并入自己的隔离副本，按同级 `overlay.sha256` 核对；勿复制 `checks/`、`Replay.cs`、J47/J48 原图或 J16 旧脚本。输入为 J46 `visuals.csv`、J47 `index.json`、J48 `index.json` 与 `bridge.json`，以及 J16 已锁定的 X 时间表和纹理导入模板。源文件缺失或 ID 不符会中止，不交付残包。

冻结素材联验输出：`D:/dnf/.agents/tmp/p4-j49/pack-g3n7ojdh/`，清单 SHA-256 `7d7e4b606d9dcd0675ba277fa191011564014553fa85cffa523cee4d393fa5b7`。两张独立图集，带确定 GUID 的 TextureImporter：Point、Clamp、无 mip、无压缩、不缩放 NPOT；每块外留 1 px 透明边，按完整原框裁剪偏移去重，未烘焙装备组合。

| 来源 | 帧索引 | PNG 输入 → 切片 | 图集 | 全部 RGBA 还原 |
|---|---:|---:|---:|---:|
| J47 | 37 | 371 → 340 | 2047×331 | 37 × 5 武器状态 × 2 袖 × 2 方向 = 740 |
| J48 | 152 + 64 | 569 → 568 | 2038×726 | 216 × 5 武器状态 = 1080 |

1,820 组合逐像素相同。`check.py` 用 J16 `built-input.sha256` 校验 152 份 Campaign 源码并在 `checks/` 副本与本组件按 Unity 2022.3.62f3 Player 引用联编通过（仅旧 M4Game 三条 CS0169）。Mono 用实际组件和替身重放排序、同帧持停、换装、左右、缺图、释放；不等于 Unity 渲染、JsonUtility 或导入实测。

## J23 接口

`DnfPixel.Adventure` 同程序集，每个席位/预览/试炼视图独立 `new LayeredHeroSprites(heroRoot, hero)`，换席位时释放旧视图，`Dispose()` 可重复调用。仅销毁自行创建的分组和 Sprite，Resources 贴图与索引不主动卸载。上层保留脚底定位、跳高、缩放、角色朝向、`hero.sortingLayerID/sortingOrder/color` 及替代整图的所有权。传入未负缩放的根节点；`hero` 是原整身 SpriteRenderer，不是根节点下的武器。

```csharp
// pose.Sample(battle) 与帧选择已完成一次，frameIndex 是外部实际选中的零基帧号。
var look = projection.Current; // J46 HandProjection：按当前席位、已提交的装备快照刷新
bool drawn = layers.TryDraw(look.Class, clip, frameIndex, facing, look.Visual, look.Sleeve);
if (!drawn)
{
    var reason = layers.Status;
    // 上层按 reason 与 look 选同职业、同装备状态的完整替代图，写入 hero.sprite 后
    // 才调用 layers.Hide() 交还原 renderer 可见性；无兼容图时不能重显旧剑。
}
```

- `facing` 只能是 ±1。剑士 `idle,0` 对应 J47 城镇 i00，并非 J16 整段待机。`X,0..34` 与 J16 `poses.json` 横斩顺序一一对应，命中 `17` = x249，`35` = x520 **仅作退出姿势**，不追加战斗帧或顿帧。`BattleHeroPose` 的 `Clip/Ms` 到外部 `frameIndex` 仍由原选择器负责。三渡、专属技能、试炼等分支切走时显式处理 `Hide()`，不可沿用前一帧。
- 召唤师 `idle,0..59` 左右共用，`walk/run,0..7` 各有左右原图；桥接使用 `start/stop/accelerate/brake/turn` 和按 J38 各 clip 的零基序号，方向取 J48 `side`（转身取目标侧）。不再横翻。两职业统一脚底 `(128,180)` 对齐 `ground.y=179.5` 像素下沿，32 PPU；剑士左向只翻一次，裁片偏移同步翻转。
- `true + Drawn` 含主动空手 `none`；`true + UnarmedFallback` 表示所选武器缺图或未注册，保持当前无武器身体、手和衣袖。J46 的 `h11_wide` 没有独立 J47 图时也按后者处理。`false` 区分 `InvalidInput/MissingView/MissingAtlas/MissingPose/MissingBodyOrSleeve/Disposed`。整组失败先隐藏所有分层和原整图；调用方先取 Status，再选择兼容替代图并 `Hide()`。显式全透的袖/遮挡片允许隐藏，例如 x340–373 手指被护手挡住。切离视图或释放前应确认原整图可用或角色根已隐藏。
- 单个 `SortingGroup` 接管外部角色排序，其下固定 `Body/SleeveBack/Weapon/SleeveFront/Hands` 五个 renderer；`weaponBehind` 时武器排在身体后，其他层不换序。受击色整组同步。J48 精灵在前景原图内。战斗刀光、命中、风场、召唤阵、影子留在组外，按事件与战役时钟独立绘制。J47 没有替旧整帧里烘焙的刀光，J23 切换前需准备单列 FX。
- 未来 Animator 的局部层只用于独立挂点装饰或表情等非命中表现。根位移、层 Sprite、遮挡序、手握点、命中事件均由原系统负责；若局部效果必须同步，用同一个规范化动作进度采样并随顿帧冻结，不为武器/衣袖另起播放时钟。

上下文：token 用量或压缩阈值不可读取，无法精确判断 90%。独占包仅在此记录，公共交接由龙统一维护。
