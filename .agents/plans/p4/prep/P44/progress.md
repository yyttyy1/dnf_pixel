# P44 · 逆桨艄公　2026-12-26 上海

`D:/dnf`，`master@0ae590c`。按龙分工交 V13-Pilot 先行包，只写本目录和 `.agents/tmp/p4-prep-p44/`。已通知 P42。[图鉴](Review/guide.png) · [半速回放](Review/motion.webp) · [64 帧透明图集](Art/pilot.png) · [动作索引](Art/pilot.json) · [剪影](Review/silhouette.png) · [战斗与声音契约](contract.md)。未提交。

## 可玩规则

- [PilotEncounter.cs](Runtime/PilotEncounter.cs) 同源首领，120 Hz、540 HP。压舷虚线跟脚，轮内第 72 拍实线锁桨，第 144 拍首浪沿船身扫过 84 拍。半血清浪、96 拍换相；二相转桨先露缺口 120 拍，再反向扫回 84 拍。每段浪各消耗一次接触，受击与防御均不重复。浪后喘息 252 拍，背面伤害 ×1.5。数字为从 0 起算的轮内 `Age`。
- 西路短闪有效窗 `[72,144)`，截住首浪，二相返浪照常；东路长照二相 `[72,228)` 提前显示双箭头缺口。每轮一次，抢按耗掉，按住不能跨轮补发。无信号也能走位绕背。预警与伤害共用判定坐标。
- [PilotBattle.cs](Runtime/PilotBattle.cs) 复用 J26 `BattleSimulation` 及其受击、守势、伙伴与技能，沿用精英回访的基础数值同步。重试保留角色构筑、已试信号和路线，换新战斗及伙伴账本。只向 P42 返回结果，不发奖励、不操作档案。
- [PilotView.cs](Integration/PilotView.cs) 复用人物外观、朝向、改键显示和战斗相机。原创斗笠、分叉长桨、鹭首小船、尾灯及八组动作由 [paint.py](Source/paint.py) 分层生成，192×160 每格，脚点 (96,148)，朝左，32 PPU。实查原尺寸、4× 锁桨及剪影；无裁边、64 帧像素互异、Alpha 仅 0/255。图鉴及半速画面由 [guide.py](Source/guide.py) 读取战斗实录，以 J26 的 `rift/field` 和剑士为展示背景与比例参考，非 Unity 截图。

## 复验

在工程根执行 `python -B -X utf8 .agents/plans/p4/prep/P44/check.py`。使用 Python 3.13 / Pillow 13、微软雅黑、Node、.NET 8 和 G08 的 Roslyn C# 9 入口，仅读取本机引擎引用库。每次另建副本，核 J26 `candidate.sha256` = `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，装 P23 与 P39，再合编 P42 真掩码、`MistVoyage`、P44 及全套 J26 战役 C#。P43 首战胜利为夹具。依赖见 [inputs.sha256](Review/inputs.sha256)；依赖变化时先对照差异，不直接覆盖证据。仅有 J26 旧 `M4Game` 三处 CS0169 警告。

生成与独立复验分别在 `tide-vxbm01a1`、`tide-cezyeya7` 通过。可核 [验证源码](Verify/PilotChecks.cs)、[检查结果](Review/checks.txt)、[16 组表](Review/routes.csv)、[返浪命中与格挡](Review/contact.json)、[回放指纹](Review/replay.sha256)。完整 `manual.json`、`flash.json`、`light.json` 由复验入口生成；两次输入及实录指纹、6 幅图鉴帧、233 帧半速 WebP 和剪影一致。

1. 剑士、召唤师 × 两路 × 原配 / 换招 × 用 / 不用信号 = 16 场从满血到胜利，均零实扣、经过两相并有背击。原配只用普通攻击，换招实测挑星 / 折返令，按同一输入时序每场约 47–93 秒，不据此作真人平衡结论。
2. 4 组停手均败，重试 310 拍和新开房逐拍一致。拒绝错配 14 组、旧 attempt 及重复胜利；返埠清路线与信号。切相清旧潮、早按/晚按/长按、不重复亮缺口、左右浪脊与边界外 1 格均过。全 159 个纵深锁点的长照安全带与首浪分离。实际返浪对照为扣 32 HP 一次或迎浪格挡一次。

## 合入与回退

正式仍等 [links.csv](../../journey/future/links.csv) 的 V12 冻结及 V13 三包。Join 在隔离副本先装 P42 的 `MistContract.cs`，再用 `runpy.run_path('…/P44/check.py')['wire'](project)` （参数为 `.agents/tmp/` 下独立项目根）拷贝运行时、界面及 `Assets/Resources/P4/MistCrossing/pilot.png`，为 `CombatSliceView` 加 partial、释放缓存帧。P42 已自备同样的 C# 接线时只补资源与 meta，勿重复拷代码。P42 `MistRooms` 与 `MistHud` 调用见契约；P67 的音效应每个逻辑 tick 消费 `Pilot.Cues`。合版前复核 P43 首战、P56 入口、P57 纪念、P61 地图及 P67 声音、缺图回镇、暂停及返埠。未验 Unity/Player、同版签收、真人、实体双机与发布。回退丢弃接线副本恢复 V12；本包无存档改动。

token 用量或压缩阈值不可读取，无法精确判断 90%。本阶段交接限 P44 独占记录，不写共享交接目录。
