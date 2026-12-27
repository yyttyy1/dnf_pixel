# V13 角色试衣镜与本机居民外观 · 2026-12-27 上海

`D:/dnf`，`master`，承接 `game_mod` 留下的 1,769 项副本、`join.py` 与 `mirror.patch`。父本为 [V13](../V13/progress.md) `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`。已交两层独立开发本，位置 `.agents/tmp/p4-game-skinjoin/`。两层无删除，后续若需要角色和居民一起使用，取第二层 `npc/Project`。

| 顺序 | 完整副本 | 对上层改 / 增 | 交付物 | candidate.sha256 文件的 SHA-256 |
|---|---|---|---|---|
| V13 → M-SKIN | `skin/Project` 1,815 项 | 10 / 46 | [清单](skin/candidate.sha256) · [56 项增量](skin/delta.sha256) · [全增量包](skin/overlay.zip) · [源码差分](skin/changes.patch) | `6e5b75bc83e8880291f4964647487315acae108b8ac3bee5f9dbe92b0a9df555` |
| M-SKIN → M-NPC | `npc/Project` 1,825 项 | 4 / 10 | [清单](npc/candidate.sha256) · [14 项增量](npc/delta.sha256) · [全增量包](npc/overlay.zip) · [源码差分](npc/changes.patch) | `276efe6572ad0c2e198d9026c840e845afc7ea500088acadf6a8a628be8f63e6` |

## 使用与复建

装备 → 试衣镜或冒险册 → 衣橱。服装、皮肤颜色、皮肤 Mod 分栏，左右转五向，试穿不改武器或存档。六肤色按角色保存，衣料包按本机职业选择。居民从街上点击交谈或冒险册 → 居民 → 居民外观，预览后点「启用」，「恢复原版」仅停用当前居民当前造型。玩家目录结构沿用 `DnfPixel/Mods/Skins`、`DnfPixel/Mods/Residents`，偏好分别在 `settings/skins.json` 和 `settings/residents/<居民>-<造型>-idle.txt`；编辑器走开发档旁 `local-appearance/`。测试只用独立合成目录。示例取 [P35](../../prep/P35/Mods/Skins) 与 [P65](../../prep/P65/Mods/Residents)，不自动安装到玩家目录。

根目录执行下列首行，在 `.agents/tmp/p4-game-skinjoin/run-*/` 生成两层。以下三条复验命令中的 `run-新目录` 换成首行实际输出；只装角色可加 `--skin-only`。`--archive` 从两份增量按顺序还原，每个文件及完整清单都锁定，已在 `run-t7303cme` 复建一致。省略 `--archive` 走 [源码安装器](join.py)，使用 [Skin](../Skin/progress.md)、P91、P33/34/51、J26 清单和本版七本图集重新烘焙。需 Python 3.12+、Pillow、Git 的离线补丁工具；编译另需 .NET 8 与 J34 `run-26m92u4k/offline` 响应文件所引程序集。始终从 `.agents/tmp/p4-game-v13/{candidate.sha256,Project}` 读取，不改上游。源码差分仅供审阅，资源及 meta 以增量包为准。

```powershell
python -B -X utf8 .agents/plans/p4/game/SkinJoin/join.py --archive
python -B -X utf8 .agents/plans/p4/game/SkinJoin/verify.py skin --home .agents/tmp/p4-game-skinjoin/run-新目录
python -B -X utf8 .agents/plans/p4/game/SkinJoin/verify.py npc --home .agents/tmp/p4-game-skinjoin/run-新目录
python -B -X utf8 .agents/plans/p4/game/SkinJoin/verify.py festival --home .agents/tmp/p4-game-skinjoin/run-新目录
```

回退换回 `npc/rollback/Project`（1,815 项）或 `skin/rollback/Project`（1,769 项），各自逐项等于对应父本；不反贴共用源码。仅移走外观文件并刷新时暂时显示原版，恢复同 ID 可重选；持久停用请在对应分栏确认卸下或恢复原版。

## 实测与范围

- 两阶段各自联编 Characters 与 Campaign，玩家、开发条件分别 294 / 299 份 Campaign 源，两阶段均仅保留 M4Game 三条既有 CS0169，动作检查只进开发条件。离线 .NET 8 回放复用真实名册、装备、战役、地图掩码、外观存储和显示源码；设备、输入、Unity 加载及 GPU 用测试壳，非关联页面与地标按钮不执行。
- [角色回放](skin/replay.txt)与[对照图](skin/comparison.png)：双职各五向 × 六肤色，同职两席肤色分开，原武器 → 巡林 → 预设 B/A → 空手 → 重装 → 重读 `item_0002`；行程和 C1-01 战斗锁。旧姿态 468 + 2,520、新姿态 94 + 748，GUI 与 Sprite 图层一致；缺追加页时对应 842 次整招回持械待机、旧动作可用。次数是槽位或采样，非独立原画数。写锁、缺图、损坏、末层衣袖失效、重装、卸下均过。对照图按 UV 与像素复原，非引擎截图。
- [居民回放](npc/replay.txt)：双职同项复验；桂婆婆用 P65，其余五人用本版原帧临时交换色道，均只在回放副本。六人 × 前后两层 × 24 帧核脚点、遮挡、帧相与身份；点选、原头像、回答、对话进度、切人、切页和关闭预览通过。拒绝其他居民的包；末帧缺失或损坏回原版，重装恢复，写锁和持久停用通过；缺内置 06B 回四帧原立绘。V13 不读取或重写 06A 选择。角色主档、备份、武器、玩家衣装选择及示例文件未漂移，生成纹理和精灵归零。

## V14 与 HubJoin 合流点

- V14 与本线同改 `CampaignHud.cs`、`M4Game.cs`、`ResidentStreet.cs`。保留雾渡/灯会入口和 `world?.Ferries.Close()`；装备页用 `OpenFittingRoom` 替换直接写袖的 `ChangeOutfit`。保留 `InitWardrobe()` 后的 `ResidentModView.Bind(LocalClothesRoot)`、销毁时两套 `Release`。`WornActions.cs` 必须同时保留 V13 剑招映射与 `PrepareCloth` 整帧预检。
- 灯会先装玩法再接居民。在**尚未接居民**且已接角色的私有 V14 合流本使用 `residents(p, True)` 逻辑：按 P51 重生含第七槽的 `ResidentModAtlas`，保留 `ResidentStreet` 的 partial 和 `DrawIdle`，在 `lanternTown/LanternView.cs` 的 `StreetImage` 用 `ResidentModView.Resolve(id, skin, image, idle)`；面板取 `ResidentStreet.ActiveSkin(npc.id, world.GuardInFestivalDress)`。节装 06A 缺图时 `ActiveSkin` 为 null，退内置 06B，不能取 06B 的 Mod。不要把 V13 的六槽表或整份 `ResidentStreet.cs` 覆盖过去。[兼容回放](npc/festival.txt) 从 V14 `overlay.zip` 逐件锁定 `LanternView.cs`、`ResidentStreet.cs`、`06A.png`，执行实际街景选图及面板，灯会开关由夹具驱动；两套独立预览、启用、重读、停用和缺图通过。未整合 V14 全工程。
- HubJoin 同改 `CampaignHud.cs`、`M4Game.cs`、`TownAtlas.cs`、`ResidentStreet.cs`。保留 Hub 页签、跳转清理、失焦、商店与 `LoadStyle`；从居民页跳走时 `CloseResidentMods()`，切换居民也关闭预览，保留桂婆婆「逛桂婆婆的商店」分支。未做 HubJoin 总合流或 M-TOWN。

仅本独占目录与 `.agents/tmp/p4-game-skinjoin/`；未启动 Unity/Player、写真实档、根工程、单机包或 Git。真人、GPU、实体双机及正式发布待验。此处兼阶段交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
