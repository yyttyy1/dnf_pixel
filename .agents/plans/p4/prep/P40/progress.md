# P40 · 双职技能学习与装配（V12-Book 预制交付）

2026-12-26 上海，D:/dnf，master。**已在个人副本合编并通过离线联测**。接收方 V12-Book / V12-Join；正式前置仍是 [V11](../../journey/future/links.csv)。根工程、共用记录和真实档未写，未提交。与 P73 冒险手记独立。

[技能页三态预览](preview.png) · [输入](inputs.sha256) · [P40 差分结果](changes.sha256) · [双职 458 个布局](layouts.csv) · [实际输出](results.txt) · [证据校验](evidence.sha256)

## 玩家路径

暮铃镇道场或随身菜单 → **技能学习与装配**。技能按 14、15、22、30、32、44 级排列，每页三招，升级跨过阈值会自动学会，不用 SP、金币、战斗或桩阵解锁，不挤掉原配。每行显示等级、技能名、耗蓝、基础冷却、作用和手动操作说明，并区分等级不足（差几级）、已学未装、已装第几槽及实际按键、可补学。无绑定时提示进入设置。远行指南的操作页也按三招翻页。

左右选槽，或直接按已绑定的三个槽键；上下选招并跨页。按交互键（默认 Z）看新旧招式，再按一次确认，暂停键（默认 Esc）取消；也可点选。选中当前槽已装的招式可卸下，换到另一槽先卸。入场锁定槽位和技能 ID，改键独立于角色档。折返令先召火狐，冲出后换位、一秒内再按同槽收回；待收倒计时优先于冷却显示。踏垒令先召矿甲犰，护垒出现后在垒后避一次正面普通飞弹。章节与回响读本席快照，单人试炼沿用 P23 仅剑士留痕开核可用挑星、远岫，召唤师无这三个槽。

## 接线和档案

1. 在 `.agents/tmp` 的独立未冻结 `Project` 中复制 P38 对照（J26 → P23 含 SoloCore → P32、P24–28）。依次调用 `P39/wire.py`、[P40/wire.py](wire.py)、`P60/wire.py` 的 `apply(project)`；同一补丁只接一次。P40 用唯一锚点，先检查再写入。脚本安装 [SkillBook.cs](Runtime/SkillBook.cs)、[SkillBookHud.cs](Runtime/SkillBookHud.cs) 及 meta，修改八份现有源码，精确路径见 changes.sha256。P60 负责手令、伙伴及护垒动作；P40 读 `Summon.Orders` 和 `SummonPact.ChoicePet` 作提示，不计时、不判伤。P73 不在本包内；`CampaignHud.Skills` 和 `CampaignTown` 技能按钮文案是本包位置，未替换手记。
2. 保留 `SaveEnvelope` v6 的 `unlockedSkills` 和 `skillLoadout` 编解码、`SkillLoadout` 校验、`InputActionId` 稳定槽 ID 及原 `SummonGrowth.Project`。旧席只对越级未学的挑星、远岫、折返令、踏垒令开放 **补学并装配**；每次确认只补选中的一招。普通 `TrySetSkill(..., out message)` 现在严格拒绝未学，P23 早期隐式补学改为 `Campaign.SetSkill(slot,expected,next,study:true)` 显式请求。`SkillPage.Review` 冻结旧 ID；`TryCommitAtomic` 在克隆上重核职业、等级、学习状态、旧 ID、重复、战斗锁，学习和换槽只提交一次。取消或失败保留旧槽与已学列表，写锁解除后重新确认。已有角色选槽不写键名，新手令目录尾增至 21/22，保留 8/17/20。

## 复验与边界

项目根运行 `python -B -X utf8 .agents/plans/p4/prep/P40/check.py`。只在 `.agents/tmp/p4-prep-p40/` 新建临时目录；重录用 `--record`（预览需 Pillow、微软雅黑），`preview.py` 可单独从 `panels.jsonl` 复绘。J26 清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，P38 清单 `7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b`，218 项输入复核无漂移。实跑 `run-re2lj5v5/Project`，C# 9 / .NET 8，203 份运行源码及测试夹具，三项 J26 未用字段警告，零错误。证据清单 SHA-256 `d36debae1f0cdb0260caf2ec08dfd606e07d526ae304e0114a17bed27eb43b41`。

- 两职各 6 档阈值前 1 XP 拒绝、到级自动学会，另验直接到 50 级。含空位各 `1+18+90+120=229` 个布局写盘、重读、入 C1-01；F/G 互换、H→K 后八种同时按键组合各遍历一次，合计 3,664 组。真实 `CharacterRoster` 剑→召→剑隔离。错职、未学、提前学、错槽、跨槽重复、过期确认、另会话抢写与战中换装均拒绝。
- 两职旧席取消与 `.writer` 锁不改原档；补学提交后 `.bak` 与原档逐字节一致；破坏合成主档后从备份恢复，再确认重放与前一次成功结果逐字节一致。卸下、换回、切席再开通过。
- `RecordedBook.cs` 以替身画布再次编译同一 HUD 方法，实跑道场入口、分页、状态文案、确认取消、重绑显示和按钮命中路径；验证矩形在面板内且不重叠。预览由这些调用离线绘制，复核三态文字宽度，**不是 Unity 截图**。P39 + P60 实战联测覆盖火狐改键后二按、按住不返、旧键无效、一次费用、矿甲犰筑垒及伙伴动作采样、35/36 拍续约、C 跳跃、回响快照与换槽锁。
- 未验正式 V11/V12 同版、P41 桩阵、远征双端、Unity/Player、实体键鼠手感和实际字体渲染。回退时停用当前副本，恢复 V11 与迁前完整角色目录；旧程序不直接打开已保存新手令的档。无上下文 token 用量或压缩阈值可读，无法精确判断 90%；仅在 P40 交接。
