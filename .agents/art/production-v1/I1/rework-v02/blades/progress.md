# I1 v02 · 四把武器与待机手持

2026-12-25 上海 · 待用户复选。看 [同姿实握和原比例](checks/overview.png) 与 [原框新旧 1×、5× 和灰度](checks/compare.png)。仅展示同一张待机，原待机剑是长度和姿势参照，不是第五件装备。

| Item.Id | 名称 | 设计 | 护手到剑尖投影 |
|---|---|---|---:|
| `worn_sword` | 旧制短剑 | 红布双结、磨损双刃、铜十字护手 | 38.9 px |
| `watchman_blade` | 巡林人短刃 | 青色斜缠柄、叶翼护手、挑尖弧腹 | 40.6 px |
| `tempered_blade` | 暮铁长剑 | 蓝穗、月形刀镡、细弧太刀 | 48.1 px |
| `gatebreaker_edge` | 断门锋 | 赤晶、金环护手、厚脊斜切锋 | 51.0 px |

原姿为 [outfit-motion-v01](../../../../swordsman/2026-12-25/outfit-motion-v01/progress.md) 的 `i00` 第 38 格（从零起算），对 [IdleV2 第 0 帧](../../../../../../Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png) 加边 (+64,+64) 后逐像素一致。原锋投影 36.4 px。这里量的是两点直线距离，弯刀不按弧长，未改变攻击距离。战斗 1×、城镇 0.44× 最近邻离线预览；缩小时细穗、缠绳、刃纹会间断，主要依靠刃形识别。

## 读取与复查

- `png/{Id}.png` 与 [manifest.csv](manifest.csv) 符合 I1 v01：透明 24²，[原品质框](../../png/) 32² 内偏移 (4,4)，[U1.1](../../../U1/CONTRACT.md) 设计显示 2×。框未重制。四个 ID、名称和品质读自 [Item.csv](../../../../../../Config/Item.csv)。
- `held/{Id}.png` 是合成单姿；`parts/{Id}.png` 与 `masks/{Id}.png` 分别为完整武器与可见蒙版。256×192、32 PPU，pivot (128,192)，右向，主握 (111,149)，护手 (114,154)，手指优先。原装四件可见层合成，去除原武器全部 331 格，`parts/reveal.png` 只在旧剑蒙版内补 105 格被遮住的衣裤、膝与靴，按新蒙版贴武器。直接叠在旧剑上会残留旧刃。
- [图标源稿](source/icons.aseprite)、[手持源稿](source/held.aseprite)：每件一个静态标签。后者从下至上为原人、补底、柄、刃、护手、手指，原人与手指锁定。两份源稿均已重新打开，标签、图层及合成 RGBA 与输出完全一致。手改请另存，重建会从 [逐格原稿](source/drafts.py) 导出。
- [复验结果](checks/report.json)：4 个 ID、二值 Alpha、透明边距 ≥1、原框装配、镜像边界及 3× 展示裁切通过。最右 x=159、最下 y=183，未碰边。按原片去剑再重组，4 张差异、旧剑蒙版中多余残留、手指冲突均为 0。6 对图标的轮廓差异最少 55 格，井底灰度相差至少 32 的最少 82 格；城镇比例两两差异最少 120 格。这是离线像素检查，未做盲认、其他姿势或 Unity 实机测试。

在工程根下依次运行，单独复查磁盘 PNG 只需最后一行。Python 3.13、Pillow 13、Aseprite 1.3.18.2；微软雅黑、Consolas 仅用于检查图。无外部图案或新增开销。pixelcore 纸样检查见 [设计记录](DECISIONS.md)。

```powershell
python -B .agents/art/production-v1/I1/rework-v02/blades/source/build.py
python -B .agents/art/production-v1/I1/rework-v02/blades/source/review.py
python -B .agents/art/production-v1/I1/rework-v02/blades/source/edit.py
python -B .agents/art/production-v1/I1/rework-v02/blades/source/proof.py
```

未改正式工程、上游稿、数值或时钟，未接入游戏，未提交。由主会话协调原物品聊天复选。token 用量或压缩阈值不可读取，无法精确判断 90%；本组仅写包内进度，公共交接由主会话处理。
