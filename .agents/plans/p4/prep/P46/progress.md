# P46 · 巡灯街 / V14-Route 预制交接

2026-12-26，`D:/dnf`，`master@0ae590c`。交付范围仅 `P46/` 和 `.agents/tmp/p4-prep-p46/`，未提交、未改根工程。预制独立可编译，不能作为 V13 冻结或 V14 同版签收。

[原尺寸灯街](Art/preview.png) · [透明图集](Art/signs.png) · [索引与脚点](Art/index.json) · [Tiled 分层源](Source/lantern_walk.tmx) · [输入指纹](inputs.sha256)

## 入口与行为

- `DnfPixel.LanternWalk.LanternRoute`：在 `lantern_walk` 入口 `(320,224)` 沿轨引车，左为铜叶 `(144,204)`，右为纸鸢 `(496,204)`。人车距离严格小于 40 才能引导；车停到目标后，主人距台严格小于 32 并重新按交互才点亮。停手、走远、按住确认、去错台都不代点。沿轨的是牵引点，车体向前景错开 59 像素，给主人留出脚点。
- 首台点亮保留辅助：铜叶提供大范围侧光，纸鸢用八向风标指认真身。次台交战走 P47 `LanternDuel`。`Resolve` 按本场序号、连续战斗拍校验。未点、燃烧、被盗、追回分台展示；同拍抢回优先于封罩和再偷，主人倒下优先于清场。守住、追回、开罩取回后均可举灯。死亡可重试本趟，重建灯车、两灯、人物和两怪，无跨场计时。
- `Join/LanternRun.cs` 在实际 J26 `CombatFrameClock` 下消费 `InputActionId`，短按跨无 tick 帧保留；`Join/LanternVisit.cs` 实现 P56 的 `IFerryVisit` 与唯一 `RegisterLantern`，`FerryTrip.KiteFirst` 传序，`Pause` 撤回返埠；不再添加战斗门。`Join/LanternAppearance.cs` 复用 J26 已穿装备与动作槽、剑士段内时间、召唤手令和伙伴，不写角色数据。
- P45 在 `M4Game.FinishLantern(ending, runId, practice, ref saved, ref message)` 实现 P57 胜利事务；同一次举灯失败保留 `runId`，拦截暂停，待重新确认成功才返镇。无 P45 的孤立预制只展示不可用并允许退埠，不生成凭据。P68 可实现 `partial void LanternSound(LanternRoute route, LanternDuel duel, LanternBeat beat)`，每拍读状态。P46 不结算技能、装备、回响、远征、经验或其他支线。

## 复验

根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P46/check.py`；仅路线可加 `--route`。依赖为本机 .NET 8 SDK、J26 的 `compile.rsp` 所列引用、Python/Pillow 与 Tiled 命令行。核 J26 清单 SHA-256 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，按清单逐件校验用到的内容并私有复制。`--record` 仅供复核上游改动后更新本包指纹。

- 实跑 J26 + P56 + P46 + P47 完整 Campaign C# 9 编译：194 源，0 错误，仅 J26 的 `townBase`、`lampGateOn`、`lampsAllOn` 三项 CS0169。二次接线拒绝。没有启动 Unity 或 Player。
- 原始方向、交互、普攻输入跑 `LanternRun` + 实际 P47 两怪（J26 `Campaign.json`、`SkillTimeline`、`SummonPact`），双职 × 两序 × 三收尾全部到达举灯；每次模拟首次写锁、暂停、同局重按成功、重复按不重交。另 4 场停手战败、重试、拒绝旧局迟包、撤回。规则层另验静止一小时、远离与反向、交互边界、长按、乱序、同拍偷回、未解封不得收尾、同拍阵亡。下表为从第二台点亮至清场的 120 Hz 拍数，保存回调用合成结果。

| 职业 / 首台 | 守住 | 追回 | 开罩 |
|---|---:|---:|---:|
| 剑士 / 铜叶 | 1019 | 1141 | 1290 |
| 剑士 / 纸鸢 | 1019 | 1227 | 1453 |
| 召唤 / 铜叶 | 961 | 1083 | 1232 |
| 召唤 / 纸鸢 | 961 | 1041 | 1319 |

- `Source/paint.py` 以本包原创图案、材质、光照与像素画分层生成水岸、夜市、木台、近栏和 24 格独立 RGBA 透明图集；`Source/signs.tsx` 外置。临时区重生成比对全部像素，Tiled 实际栅格化 640×360 与运行底图差异 0 像素；原尺寸预览、透明图集、铜叶台 4× 局部已看图。预览为素材合成，不是引擎截图。

## 正式接线及回退

V13 冻结后由 V14-Join 在同版独立 `Project` 上复用 P56；`python -B .agents/plans/p4/prep/P46/apply.py <独立副本的Project>` 一次装 P46 和 P47 到 `Assets/Campaign/Runtime/Adventure` 及 `Assets/Resources/TownV02/Lantern`，不要再贴 P47。之后接 P45/P57 事务及 P68 声音。缺图或尺寸不符通过 `TownCanvas.Load` 拒绝载入，由 P56 保留候钟埠；此路径为静态核对，未做引擎缺图测试。主城、青棠、实际存储事务、声音和正式同版接线由对应包复验。退回时弃用整份临时副本，取 V13 冻结候选和迁前档。

未验 Unity、Player、真人手感、实体双机与正式发布。token 用量或压缩阈值不可读取，无法精确判断 90%；本交接遵守 P46 独占写入限制。
