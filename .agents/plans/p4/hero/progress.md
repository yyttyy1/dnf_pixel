# 战斗剑士 · 2026-12-26

[关键姿势，原装朝右 / 双换朝左](preview.png) · [打包](build.py) · [规则实测](verify.ps1)。策划 4.0 委托本组选择可改版本。交付给主会话合流，未启动 Unity 或改共享文件。

- 复制 `Runtime/*.cs` 到与 B 的 `BattleSimulation` 同程序集；复制 `Resources/P4/hero/` 到 Unity Resources 同名路径。四张 2048² RGBA、Point、无压缩、无 mipmap，32 PPU；`poses.json` 存左下原点矩形、脚底 pivot、起始毫秒。`monsters/Replace/Adventure/CombatSliceView.cs` 已接 `motion.Available`、`Draw(battle,heroRoot,hero,heroShadow,sweep,guardAura)`、`Dispose()`；`wardrobe/Runtime/Wardrobe.cs` 已接 `BattleHeroArt.Outfit`，0–3 对应原装、阔袖、宽剑、双换。战斗只读快照，`BattleSimulation.HeroFlightMs` 为现有剩余跳时的只读投影。
- 自有源稿 `art/swordsman/2026-12-25` 下 `outfit-motion-v01` 的待机、慢走、跑步；`B1-recovery/H5…H9` 的跳跃、受击、横斩、追斩、破势；`H10/clean-b` 的回风守；`H11` 的替换件。`art/production-v1/F1/v02` 的刀光与盾光按后光、人物、前光合成。原待机较矮，按靴底放大约 1.2 倍使衔接高度一致。3/4 站姿和侧身动作的脸部画法仍有差异。战斗单方向键先短步后跑，未更改速度或判定。四个扩展技能以分段时间重用四招原稿，并非专属动作。仅正常战斗 `CombatSliceView`，不替换单人试炼和道场。
- 从仓库根运行 `python -B .agents/plans/p4/hero/build.py`，Pillow 重组图集后按矩形和脚底读回 195×4 姿，逐像素一致。执行 `& .agents/plans/p4/hero/verify.ps1`，.NET 8 + B 规则 701 tick，8 技能、10 次命中和顿帧、重复绘制、格挡撤光时序、走跑、跳跃落地抢挡、受击、空中重试均通过。与 monsters、monsterfx、B 真实战斗脚本一起引用 Unity 2022.3.62f3 DLL + netstandard 2.1 的 csc 编译通过。未进行 Unity 实机显示、实际性能或真人观感验收。

token 用量或压缩阈值不可读取，无法精确判断 90%；共享交接由协调会话负责。
