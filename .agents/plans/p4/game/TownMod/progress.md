# M-TOWN · V14 暮铃镇本机外观 · 2026-12-27 上海

`D:/dnf`，`master`，仅 `game/TownMod/` 与 `.agents/tmp/p4-game-townmod/`。交龙和唯一合流人。父本 [V14](../V14/progress.md) 1,836 件 `b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421`。可读 `run-wbv5yygs/Project`；从 [增量包](overlay.zip) 复建的 `run-5mv2quws/Project` 逐件相同。两份 [候选清单](candidate.sha256) 均为 **`0d26677d7d93448bfa1f0ca9e6cab156fea423b455f2471b1918cec132c8bd7d`**，1,899 件，970 个不同 GUID。相对 V14 [改 14、新增 63](delta.sha256)，无删除。仅三类外观，保留存档读写版本 14。

## 试用

按需解压 [示例包](examples.zip) 到本机 `DnfPixel/`，让下表目录直接位于其中；编辑器使用开发档旁的 `local-appearance/`。示例共 42 件，不写入工程或自动安装。实际复验只解压到独立合成目录。目录按本机保存，玩家切换角色时肤色、装备及内置灯会选择仍以该角色为准。

| 入口 | 可选示例 | 偏好 / 关闭 |
|---|---|---|
| 装备 → 试衣镜 / 冒险册 → 衣橱 → 皮肤 Mod | `Mods/Skins/ember-maple`、`lilac-orbit`，来自 [P35](../../prep/P35/Mods/Skins) | `settings/skins.json`，同职业共用。试穿原装 → 确认卸下 |
| 点击居民 → 居民外观 | `Mods/Residents/ginkgo-tea`，来自 [P65](../../prep/P65/Mods/Residents) | `settings/residents/`，按居民和实际造型独立保存。恢复原版 |
| 街区图 → 镇景 Mod → 重新读取 → 启用这套 | `Mods/Towns/jade-koi` 锦鲤游街，来自 [P66](../../prep/P66/README.md) | `settings/town.txt`，本机一套。恢复原街景 |

预览不保存。移走目录再重读或重开时临时显示当前剧情原景，同 ID 重装后仍可恢复；要长期停用应在面板确认。缺图、无效包或部分纹理上传失败时整包停绘。保留 [P52 协议](../../prep/P52/protocol.md)：四个固定 64×32 槽，只绘于暮铃镇，节庆挂饰仅在铜叶或纸鸢图实际存在时绘制。可用 [锦鲤绘铺](../../prep/P66/index.html) 制作兼容包。

## 复建和回退

根目录执行，Python 3.12+。首行按清单锁定父本、ZIP 成员及目标摘要，自动新建 `run-*/Project`；可加 `--parent <还原的V14/Project>` 指定等值父本。另加 `--from-source` 可改走 [源码装配](join.py)：使用 [SkinJoin](../SkinJoin/progress.md) 的角色增量、含节装的居民安装函数、P91 和 P52，需 Pillow、J26 的 `candidate.sha256`。两条路径均已验证。第二行替换为首行实际目录；如另指定父本，第二行同样传 `--parent`。

```powershell
python -B -X utf8 .agents/plans/p4/game/TownMod/join.py
python -B -X utf8 .agents/plans/p4/game/TownMod/check.py .agents/tmp/p4-game-townmod/run-wbv5yygs/Project
```

[复验器](check.py) 可单独加 `--only compile`、`art`、`wardrobe`、`routes` 或 `rollback`。需要 .NET 8、Pillow、SkinJoin 的 J34 `run-26m92u4k/offline` 响应文件及其引用，和 V14 的 P84 / J43 托管夹具。仅接受本独占目录内相同指纹的工程。校验时每个回放都用新目录，路线夹具只在该次 `matrix/` 复制本操作。`run-wbv5yygs/rollback/Project` 已恢复至 V14，1,836 项逐件相同，父本及交付本复核无变化。工程回退切换至这一独立 V14 副本；保留外观设置即可，未增加角色档字段。

## 合流接线

- [三类差分](changes.patch) 供审阅，素材与 meta 取完整增量包。若只需镇景，先接到 [V14 + 角色 + 七槽居民](appearance.sha256) 1,892 件，再对 [镇景差分](town.patch) 和 [11 项清单](town.sha256)。合流本有 Hub 或新玩法时按下列锚点移植，不能整份覆盖 14 个共用源。无需再跑 P91 全量安装或叠加 V13 的居民增量。
- `M4Game.Awake`：`InitWardrobe()` → `ResidentModView.Bind(LocalClothesRoot)` → `canvas.LoadScenery(LocalClothesRoot)` → 原 `canvas.Appearance`。`OnDestroy` 保留出航及大厅清理、`canvas.Dispose()`（内含 `ClearScenery`）、`ReleaseSkinMods()`、`ResidentModView.Release()`。`WornActions` 保留剑招和 `PrepareCloth`，`LayeredHeroSprites` 保留同帧预检。
- 居民沿用 `ResidentStreet` 的 partial、`DrawIdle` 和 `LanternView.StreetImage`，以实际 `skin` 调 `ResidentModView.Resolve`。面板取 `ResidentStreet.ActiveSkin(npc.id, world.GuardInFestivalDress)`；缺 06A 时返回 null、显示内置 06B，不能套常装包。保留居民切人、离页清预览，合流时保留商店入口。
- `CampaignHud.StreetMap` 在返回按钮左边进入 `OpenTownMods()`，保留 `ModLocked`、灯会和出行分支。若街区图已换页，沿用该方法；入口须先退出地图、同步面板、再进入 `AtlasPage.TownMods = 152` 并刷新。`TownAtlas` 在 900×450 内容区调用 `DrawTownMods()`，离页释放 `canvas.Sample`。此页编号为内部页，不放入连续页签索引。保留试衣镜 `OpenFittingRoom()`。
- `TownCanvas.Draw` 与 `Overview` 都在 `Paint(0)` 后叠加，街景取 `TownLampVisible(world)`，总览和公告试景取 `FestivalTexture(scene)`。后绘桥钟、剧情、章饰、传闻、航灯、花灯、南街阵和人物。通行掩码、热点、坐标、任务和网络协议不变。

## 已验证

- `run-wbv5yygs/player-code` 与 `development`：C# 9，Characters 和 316 份 Campaign 源，两种条件均通过，只有旧 `M4Game` 三条 CS0169。试衣动作检查仅在开发条件出现。[直接输入](inputs.sha256) 与 [证据](evidence.sha256)。
- [换装及同屏回放](replay.txt) `check-sci_tcsu`：双职各 8 种三类外观组合 × 3 个试景状态，实装武器更换、预设 B/A、空手、重装、同职两席、五向六肤、原动作 468 + 2,520 次与新增 94 + 748 次；六居民各 24 帧 × 前后两层，头像、交谈、切人和离页；三类写锁、缺失、损坏、重装、持久停用，角色档与备份隔离，生成纹理及精灵归零。[同屏图](comparison.png) 是 `TownCanvas.Draw` 的坐标、UV 和实际上传像素复合，上剑士下召唤师，左原配右三类启用；略去程序阴影、章饰和地标等记录器外图层。
- [镇景路线回放](routes.txt) `check-4g65ghzd/matrix`：223 源，4,974 项断言。四章 × 三路；双职 × 未修/桥/钟，按实际掩码走到 12 热点及南街阵、互动后抵候钟埠，五门逐个开启提示再取消、返回西落点；四次有主动任务的往返均比对启停前后 90 个路径点，跨镇引路到摆渡牌。12 局巡灯和 54 组原装饰记录分别与 V14 [routes.csv](../V14/routes.csv) 及 [layers.csv](../V14/layers.csv) 逐字节一致。实际 `SideStore` 选景、青棠常装/节装各 24 帧、独立启停、缺节装退原常装、灯图缺失、上传失败均通过。青棠试验包仅在临时目录用本版帧换色；路线夹具主角用标记，实装由上一组验证。
- `run-5mv2quws/check-2vo5uwxn`：[四槽图](tiles.png) 自上而下为原版、关灯、铜叶、纸鸢。四框与七幅剧情状态和两幅原花灯的非透明区无交集，框外 RGB 零变化，示例 ZIP 42 件与来源一致。以上为托管离线复验及离线图，未启动 Unity 或 Player，未验证真人、GPU、实体双机或整合后版本。

只读使用上游；未写根工程、真实档、单机包、Git 或共享记录。此处兼独占阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
