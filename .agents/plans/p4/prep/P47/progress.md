# P47 · 百工灯会 / V14-Mask · 2026-12-26 上海

龙收：独立开发包已完成，基线 `D:/dnf`，`master`，未提交。当前为 J26 + P46 规则实测；V14 正式接入仍按 [links.csv](../../journey/future/links.csv) 等 V13 冻结与 V14-Join 合流。只交 P47 与本机 `.agents/tmp/p4-prep-p47/`，未动根游戏、真实档、其他包和共享记录。token 用量或压缩阈值不可读取，无法精确判断 90%。

直接打开[动作图鉴](index.html)，可暂停、逐格、左右镜像；[原尺寸](Art/guide.png)、[剪影](Art/shapes.png)、[透明图集](Art/masks.png)、[帧索引](Art/masks.csv)、[原稿](Art/paint.py)和[设计记录](Art/DECISIONS.md)。独立原创，已在本地 Edge 无界面模式查看首屏，两角色、图集裁切、操作提示可读；未作真人手感或审美签收。

## 入口与权责

- [LanternDuel](Runtime/LanternDuel.cs) 是两战与三条取火路径；[LanternActions](Runtime/LanternActions.cs) 用 J26 `CombatCommand`、剑士 `SkillTimeline` 与召唤 `SummonPact`，只提供原配动作，HP/MP 同步 100，两战共享，默认输入无伤敌。火狐和石兽召出后需另发攻击令，雾鸮沿 J26 首次拦截。长按位不会自动发令。灯芯没有 HP，也不是碰撞目标。假身只供显示。
- [LanternMasks](Runtime/LanternMasks.cs) 按相位给出 `SpriteIndex`、文字与方向。80×80 格、8×8，左上原点，脚点 (40,72)，原画朝右，按 `EnemyFacing` 翻转。`WarningX/Y` 和半宽半深与实际命中共用；`SafeX/Y` 标背侧。`SegmentT`、`LastSummon`、`WardTicks` 等供 P46 接原主人动作。已将接口发给 P46、P68。
- V14-Join 在冻结副本将 `Runtime/*.cs` 与 P46 两个 Runtime 文件放入 **Campaign 同一程序集**（用到 internal），如 `Assets/Campaign/Runtime/Features/Lantern/`。复制 `Art/masks.png` 原字节至 `Assets/Resources/TownV02/Lantern/masks.bytes`，SHA-256 `a0ebe854b6840e0ac1bd5fe5851f87aab2f1afc48c5aaf996e75102909f9747e`。不要复制 `Check.cs` 到游戏。现成调用在 P46 的 [LanternRun.Frame](../P46/Join/LanternRun.cs)、[LanternVisit](../P46/Join/LanternVisit.cs)、[LanternAppearance](../P46/Join/LanternAppearance.cs)，只装一份。P46 持有地图、引车、灯台、举灯重试和一次事务，P47 无存档、无奖励入口。

```cs
// 仅在第二次点灯使 route.InCombat 上升沿时创建；重试必须换新对象。
var duel = new LanternDuel(route.Aid, summoner, route.X, route.Y, config);
int attempt = route.Attempt;
// 以下每个新战斗拍调用一次，含 None；结束后停止。
LanternBeat beat = duel.Step(command);
if (!route.Resolve(attempt, duel.Tick, beat) || route.Ending != duel.Ending)
    throw new InvalidOperationException("巡灯时序错误");
```

## 120 Hz 时序

铜叶先点给大范围侧光、争纸鸢；纸鸢先点给方向风标、争铜叶。开战后第 140 拍到台，提袋 96 拍。第 236 拍前击中即守住；第 236 拍命中合并 `Theft | Reclaim`，P46 一次消费最终为追回；逃逸 192 拍内命中为 `Reclaim`，末拍 428 命中也只报追回。每局仅一次偷火。放走报 `Sealed`，先击退狸，再引出灯罩傀。

傀近身锁向 108 拍、前扫、抡罩 28 拍、开罩 186 拍。封壳时开罩仍要背侧命中，才报 `Uncovered`；其后改为空罩，开罩期间均能追打。错过会再次举罩。`Duel.Sealed` 指当前封火，`Route.Sealed` 保留曾被封火的历史供结局使用。第二战完成才报 `Cleared`；`Fallen` 后终止旧拍，重新引车。P68 按合并事件优先播夺回，`Raise` 预警，`Open` 可侧击，`Uncovered` 成功取火。

## 独立复验与边界

根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P47/check.py`（Python 3.13 / Pillow 13 / .NET SDK 8.0.408）。[脚本](check.py) 校验 J26 清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` 及用到的各项，复制输入至独占临时区，禁 NuGet 源，C# 9 编译 [Check.cs](Check.cs)，读真实 `Assets/Data/Campaign.json`。对照[输入指纹](inputs.sha256)、[实测结果](results.txt)、[关键拍记录](replay.csv)；`--record` 仅用于审核后重锁，默认不更新证据。图集由 `python -B .agents/plans/p4/prep/P47/Art/paint.py --check` 内存重绘、按字节对照。

- 默认复验通过，编译 0 警告 0 错误。两职 × 两序 × 守住/夺回/失守开罩共 12 场均只用移动与原普攻，627–1287 拍。每场从独立新引车开始把录下的完整输入逐拍重放，对照主人、敌人、灯、预警、帧号与结局，无差异。CSV 只保留动作与事件关键拍，不是全量输入档。
- 4 组同拍抢回不重偷、4 组最迟追击、4 组无人操作倒下后重引/旧场次拒绝、4 组封火正打拒绝后绕背成功（含格挡、护盾、跳避）；另验假身无伤、仅召出和长按不追击、手令命中后冷却不重结，停手不会自动通关。64 格 RGBA 各不相同，20 色，未碰画布边缘，脚点固定。
- 未验：V13 冻结后兼容、V14 同版地图/音效/切景及事务、缺资源降级、Unity 或 Player、真人。退回时移除独立接线和图集，整体回 V13 副本与迁前档；单独本包只需舍弃临时编译目录。未引入需逆迁移的字段。
