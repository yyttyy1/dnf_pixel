# 城镇三处文案补丁 · 2026-12-25

[补丁](M3-U4-copy.patch) 叠加在 [hud-visible 的 M3-U4.patch](../hud-visible/captures/M3-U4.patch) 应用后的 `Assets/Scripts/Adventure/M3TownHud.cs` 上。仅改三处 `Text` 的文案参数。**未经实拍**，未编译或启动 Unity，未接入正式工程。

| [原问题](../hud-review/progress.md) | 新文案与换行 | 640×360 估宽 / 框宽（px） | 1280×720 估宽 / 框宽（px） |
|---|---|---:|---:|
| 道场「次。」 | 手动战斗，可重练本房。四槽装备与强化生效，首通只奖励一次。 | 348 / 404 | 522 / 808 |
| 裂墙「后。」 | 仅 `Compact` 下的 `cracked_wall` 在原描述分号后换行，宽屏沿用原文。 | 156、204 / 340 | 540 / 680 |
| 工坊「级。」 | 首行 `成功率 {rule.successChance:0%}`，次行「失败只耗材料，不碎装不掉级。」去掉建议稿的顿号给小屏留一字。 | 96、168 / 180 | 144、252 / 360 |

在工程根运行 `python -B -X utf8 .agents/art/maps/dusk-town-rework-v1/production-a/hud-copy/check.py`（Python 3、Git）。[检查程序](check.py) 已通过：在本目录临时副本还原 HUD，核对 `Town.cs.src`，执行 `git apply --check`、应用、逐字比对三处参数外的内容及反向还原。原有条件、键位、概率表达式与动态描述均保留。按旧 `text.tsv` 的字号、框宽及配置中 100%、75%、50% 估算，每字符按一字宽；实际字形、换行和按钮间距待两档复拍确认。

token 用量或压缩阈值不可读取，无法精确判断 90%。
