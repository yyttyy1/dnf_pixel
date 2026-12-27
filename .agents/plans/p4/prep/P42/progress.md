# P42 · 雾渡夜航地图 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`。V13-Map 隔离预制包，最终 HUD 已离线复编。只写 P42 包和 `.agents/tmp/p4-prep-p42/`；已向 P67 提供临时副本接线入口。未提交。

## 交付与接入

- [地图契约](contract.md) 与 [热点](Masks/mist-hotspots.json)：640×360，左上原点、脚点半宽 20，互动半径严格小于 32。选路确认前可改道；缆桥胜获短闪，苇滩胜获长照。原地返图，北栈桥试灯后方可登船。重试换战斗实例、保留本趟路线与信号；返埠清空，图或掩码不可用则交 P56 回镇。
- [MistVoyage](Runtime/MistVoyage.cs) 负责沿路移动、视线与确认、信号和旧战果拒收；[MistVisit](Runtime/MistVisit.cs) 接 P56 生命周期、P61 九格图和输入；[MistHud](Runtime/MistHud.cs) 把路线提示移到左上，避开船帆手势；[MistRooms](Runtime/MistRooms.cs) 接 P43/P44 固定步战斗；[MistRecord](Runtime/MistRecord.cs) 在胜利后交 P57 记录，待写时只允许重试收录。
- 正式按 [links.csv](../../journey/future/links.csv) 等 V12 冻结，由 V13-Join 在干净副本依次装 P56 `apply`、P57 `wire(project,13)`、P44 `check.py:wire`、P43 `wire.py:install`，最后 `python -B -X utf8 .agents/plans/p4/prep/P42/pack.py <项目副本>`。P42 加入运行时、资源、meta 和 `M4Game.DrawStage` 分派。不要在离线回放副本重复安装战斗代码。只允许 `.agents/tmp/` 下 `p4-v13-map`、`p4-v13-join`、`p4-prep-p42` 和约定的 `p4-prep-p67`，拒绝目标重定向、已有资源或重复挂接。回退丢弃副本，恢复 V12 和迁前档。

## 实测

工程根执行 `python -B -X utf8 .agents/plans/p4/prep/P42/run.py`（不用 `--fixture`）。本次目录 `.agents/tmp/p4-prep-p42/mist-vney6kye/`。J26 `candidate.sha256` = `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。仅取必需代码、配置与引用，P30 回城回调用既有 `world.OnHomecoming` 适配；P15 生成合成档，P19 启动离线编译与回放。

| 留档 | 项数 / 口径 | SHA-256 |
|---|---|---|
| [sources.sha256](Review/sources.sha256) | 222，工程根相对路径 | `6d8e20ac38b548a5524e5d1e35f70288b9e95f10f5810883bab7c1fb44a641ae` |
| [inputs.sha256](Review/inputs.sha256) | 212，回放副本相对路径 | `59ba5782ecb2e7a3f5439d33bd17794e02285335e02ba68cef7ba1889d9f5a57` |
| `Review/play.log` | 逐字节本地副本，按仓库规则忽略 | `f360cd4ab80fa0a3a48aa94f2f6aff193ccaf042283567ab6af4b17055ae7bb2` |

两份清单逐项复核无差异。Windows64 C# 9 离线编译 203 个源文件、.NET 8 驱动合编 208 个通过；仅 `M4Game` 既有三处 CS0169。P43/P44 实际 Runtime、Integration 参与合编，P61 `mist-atlas.png` 与安装的 `.bytes` 完全一致（`028c8ba323670b52ee7b671f74c78def446b6be7283231293908b64d1de84be8`）；1920×1080 RGBA 九格非空，两路掩码都落在栈道不透明像素内。另已核 P43 三张及 P44 一张战斗 PNG 可解码、资源名相符；离线回放不装载战斗贴图。

- [地图检查](Checks/VoyageChecks.cs) 131 项通过。初到 22,249 个开放像素；两路胜后各 21,709，试灯后各 24,121，均全连通、可走回南端。含确认前改道、试灯后撤回、长按、隔墙和拐角、错路信号、过期战果、缺图及损坏或交换掩码。
- [回放](Checks/Replay.cs) 剑士与召唤师各走两路，真实首战及艄公均先停手落败，再经输入指令重试获胜。西路写锁中不发纪念，解锁重试落盘；换东路复胜后读档等值。去除首航纪念键后与原合成档逐字相同。

同版待验：V12 原配/换招 × 用/不用信号完整 16 组、五门和三路摆渡、加载中断及换角、P67 音效、P72 纪念与渡口实景、HUD 实机遮挡和输入手感。未运行 Unity/Player，未做真人、实体双机或发布验收。token 用量或压缩阈值不可读取，无法精确判断 90%；交接限本包。
