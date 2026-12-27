# 2026-12-26 · 角色衣橱

剑士两款衣袖与两把佩剑可独立试穿，四种组合对应 H11 原创 `base/sleeve/sword/both`。站立、行走、奔跑、转身预览复用镇内图集原帧和脚底，不推进人物移动。可还原试穿；确认后同步城镇、战斗外观，不更改装备数值。角色对应的存档路径旁增加 `.wardrobe` 四字节外观记录，备份 `.bak`。先载入候选全部五页，再原子保存，最后切换展示。无记录穿原装，损坏时回退至备份或原装，写失败保留当前搭配。

接入 B：复制 `Runtime/*.cs`，以 `Replace/Adventure/TownCanvas.cs` 替换 B 同名脚本。`M4Game.Awake()` 在 `canvas = new TownCanvas();` 后调用 `InitWardrobe();`；父级页调用 `DrawWardrobe(Rect area)`；`CampaignHud.ChangeOutfit()` 整个函数体替换为 `WearWardrobe((world.Look + 1) % 4);`，让手记快捷按钮同样保存。依赖 `roster` 的 `RosterSavePath()`、`RosterName`，`hero` 的 `BattleHeroArt.Outfit`，`residents` 的 `ResidentStreet.Draw(world, false/true)` 已按约定加在主角绘制前后。没有新资源。

根目录 `python -B -X utf8 .agents/plans/p4/wardrobe/verify.py` 已通过：Unity 2022.3.62f3 编译器与 B 运行时托管库离线编译（其他三组仅接口替身）、Mono 临时双角色四搭配重开、损坏恢复、文件占用与失败回滚、主档字节未改；20 页共 1184 帧非空格位核对。已查看[本机试衣镜合成抽样](../../../tmp/p4-wardrobe/preview.png)（列：原装、换袖、换剑、同换，行：站、走、跑）。未启动 Unity 或 Player，实际多组接入及点击体验由主会话合流复核。

token 用量或压缩阈值不可读取，无法精确判断 90%。本记录只在独占包内交接。
