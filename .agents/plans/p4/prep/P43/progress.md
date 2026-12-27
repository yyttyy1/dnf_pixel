# P43 · 雾渡夜航首战 · 2026-12-26 上海

隔离开发完成。[动作图鉴](Review/guide.png) · [剪影](Review/silhouettes.png) · [接口](contract.md) · [J26 8 场](Review/p4-j26-matrix.csv) · [新旧配招 16 场](Review/p4-prep-p38-matrix.csv)。D:/dnf，master，未提交。仅本包与 `.agents/tmp/p4-prep-p43/`。正式 V13-Crew 待 V12 冻结后对同版重验。

## 首战

- 复用 J26 `BattleSimulation` 双职、装备效果、消耗、冷却、判定与防守。按回访战约定在构筑副本同步生命 / 蓝量 100、攻击倍率 1、防御 0。战斗单独接收 `CombatCommand` 和主人的交互按下沿，固定 120 Hz，不接悬赏、战役结算、奖励或存档。敌人先于判定死亡时直接胜出。
- 一轮 360 拍。73 起虚框，144 锁定；240 先处理输入，再判一次 26 基础伤害。缆爪蟹 192 生命，锁脚点 ±64×24，145–240 真实命中独立绷索结可打断。罩灯蛾 168 生命，灯在 (486,500)/(708,500)，锁前靠近点亮一盏，换灯使前灯熄灭；未点灯追人。末 24 拍飞向锁定点，落地判 ±76×32。点灯后离开实框才获破绽，站灯上硬接无破绽。两种反制成功后余下本轮伤害 ×1.5。
- 地图分配 `Attempt` 并保存路线。仅胜出按路线交 `ShortFlash` 或 `LongLight`，不看评级。重试新建房；撤离销毁绳结、灯、伙伴、待输入。P67 读取 `CrewCue` 位集，未在本包播放声音。

## 复验

项目根执行 `python -B -X utf8 .agents/plans/p4/prep/P43/check.py --all`，C# 9、.NET 8.0.408、G08 本机离线引用。每次新建私有目录比对输入指纹、结论与全量逐拍 CSV 的 SHA-256。`--record` 只用于确认过上游变更后重签本包 Review。两份清单均以 `.agents/` 为基准，实际复制的每一项候选输入先对照对应候选目录的清单。最后一次记录：

| 来源与回放 | 输入清单 SHA-256 | 实测 |
| --- | --- | --- |
| J26 `e5583e76…7f00e`，`crew-_1jpn8iw` | [c7791fd932696c40bd86c517358fdda986cbecd0de34be6bf969e5bd136ff616](Review/p4-j26-inputs.sha256) | 双职 × 双路 × 原配走位普攻 / 主动反制，8/8 无伤 |
| P38 `7353162b…2b83b` + P39，`crew-6rs5f0vi` | [31f004e4ea8dcc405f61e186b71f199a44574b570c55dcda54ad369987d31659](Review/p4-prep-p38-inputs.sha256) | 再加新配招，16/16 无伤，1032–2903 拍 |

两份均与 P42 `MistVoyage`、实际双路掩码、`MistContract` 合编。站定 1320 拍战败 → 地图原路重试 → 拒绝旧局、错误信号 → 实际输入打完 → 去重回传 → 北栈桥试灯 → 返埠清空。逐拍记录见 [J26](Review/p4-j26-traces.sha256)、[P38](Review/p4-prep-p38-traces.sha256) 对应私有目录。未注入胜利，未改位置、血蓝或冷却。额外实测：纵深 16/17、22/23 拍受击边界，144/145/240/241 拍断索，远岫、挑星、折返令、踏垒令各自可断索，左右点灯、临锁换灯、锁后拒绝、远处及伙伴不代按、长按不续灯、点灯不躲受伤、退出封场。只有基线 M4Game 三条 CS0169。

## 交付与回退

1. `wire.py` 的 `install(project)` 在 `.agents/tmp` 的独立副本内扩展 `Adventure/CombatSliceView.cs`，放入 `Runtime` 及 `Integration` 到 `Assets/Campaign/Runtime/MistCrew/`，三张 PNG 到 `Assets/Resources/P4/MistCrossing/`。已由 P42 合流脚本复制源码时单用 `hook(project)`，补 PNG 与资源元数据，勿重复贴。与 P28 已有局部类兼容。P42 `MistRooms.Start/Step/Clear`、`MistHud.DrawMistStage/DrawMist` 负责地图接入。
2. [源稿](Source/paint.py) 由本包原创，未取外部图片；按 pixelcore 关节、翼形与轮廓方法，用原生像素输出工程指定的真透明 [蟹](Art/cable-crab.png)、[蛾](Art/lantern-moth.png)、[灯与绳结](Art/crew-props.png)。[索引](Art/index.json) 记录每帧边界与摘要，两套共 96 个独立帧，128×128，32 PPU，脚点 (64,116)。Pillow 13 重出 `python -B .agents/plans/p4/prep/P43/Source/paint.py`；`python -B .agents/plans/p4/prep/P43/Source/guide.py .agents/tmp/p4-prep-p43/crew-6rs5f0vi` 用真实战斗第 98/150/252 拍重绘图鉴，需本机微软雅黑。已检查两套全图、留边、透明度、剪影及对照图，非实机截图。
3. 未验 Unity 导入、Player、真人手感、设备、音画和整趟夜航同版；回退在合流副本恢复原 `CombatSliceView`，并一起撤回地图首战引用、本包脚本、资源及对应 meta，退 V12，保留旧档。token 用量或压缩阈值不可读取，无法精确判断 90%。
