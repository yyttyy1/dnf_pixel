# I1 v01 · 铃庭工坊物品与空槽

2026-12-25（上海）· 原创候选，待审。看 [名称与 ID](checks/index.png)、[原大](checks/native.png)、[原大灰度](checks/gray.png)、[去框对照](checks/compare-3x.png)、[装框原大](checks/slots.png) 和 [4× 检查](checks/slots-4x.png)。`checks/work.png` 是首批联调沿用的 6× 排列，最终核对以 `index.png` 为准。未接 Unity。

## U3 / F4 只读取图

| 键 | 路径 | 源像素 |
|---|---|---|
| 正式 `Item.Id`（11 装备，4 材料） | `png/{Id}.png` | 24² |
| `weapon / top / boots / accessory` | `png/empty_{Slot}.png` | 24² |
| `common / rare / epic` | `png/frame_{Rarity}.png` | 32² |

按 [U1.1](../U1/CONTRACT.md)，井底 `#1A2036`，品质框对齐槽左上，图标贴在源坐标 (4,4)。2× 最近邻时框 64²、图 48²、图标偏移 (8,8)，不裁边，无压缩、无 mip。空位无品质框。焦点外扩 4 设计单位；数量、按键、锁标、名称、强化等级交给界面。图标不表示开放条件。[manifest.csv](manifest.csv) 逐件列出路径、边界（右下开区间）、不透明像素数与文件 SHA-256。配方按 OutputItem，掉落仅 EntryKind=item 时按 Entry，消耗材料按 MaterialCosts 的 ID；经验不在 I1。正式表的 `gatebreaker_edge` 有定义但未见于配方和掉落，图不代表可获取。

## 形状与复核

按 `docs/美术并行排期与提示词-v1.md` I1 和 [设计记录](DECISIONS.md) 手排色标。提示：旧制短剑直刃打缺、棕红缠柄；巡林人短刃弯尖兜手；暮铁长剑窄身长锋、两翼护手；断门锋双轨宽背、城垛剑尖。巡山护符仿山门、带双穗；回响佩饰为留空旋纹；守势徽记为宽肩尖盾。铜扣数从单、双到冠，避免单凭颜色传达品质。衣甲分斜襟和板甲，鞋分软底低帮和后翼高靴，材料分矿簇、断木、门角和盘绳。

已目视看过原大、灰度、装框、放大对照和真实长名「巡林人短刃」「暮铃铜丝绳」与焦点/锁标例。无框叠同一井底后取 Pillow L，武器六对与饰品三对，亮度差至少 32 的格数最少分别为 120、180；Alpha 蒙版相异最少分别为 79、100 格。最接近的两支直刃仍靠缺口和护手区分，建议实机再验。数值只排查重复，未做玩家盲认或 Unity 缩放检查。[report.json](checks/report.json) 记录输入哈希、同槽逐对数据、3 个配方、13 条物品掉落和 3 级强化的引用。

## 源稿与复验

`D:/dnf`，master `ffbfc53` 及并行 U1.1；只读正式表 `Config/{Item,Recipe,DropTable,Enhancement}.csv`、M2AdventureHud、M2 养成说明、U1 规格和组件。采用 pixelcore `formats` §7 独立 UI 层，全部图案为本包原创手排像素，色标来自 U1.1，未引入外部图标。Windows 微软雅黑、Consolas 仅用于检查图，不分发字体。使用现有 Python 3.13 / Pillow 13、Aseprite 1.3.18.2 批处理，约 24 分钟，零新增开销。

[像素格](source/pixels.py) 为复建主源，每字符一格，点表示透明。可直接编辑 [19 张图标](source/items.aseprite) 与 [3 张品质框](source/frames.aseprite)，每帧按 ID 标记，均为静态单图。重开后标签、RGBA 全部相符。手改 Aseprite 请另存新版；重建不会反写像素格。工程根执行：

```powershell
python -B .agents/art/production-v1/I1/source/proof.py
```

上述命令先从磁盘读回并核验，再刷新清单和检查图。若重绘，先运行同目录 `build.py` 重建 PNG、`edit.py` 重建并重开两份 Aseprite，再运行 `proof.py`。三步均仅写本包；跨包读取用 `-B`。
