# P48 · 双影馆 → V15-Mirror

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。隔离开发包已交，正式接入等 V14 冻结。仅写 P48 和 `.agents/tmp/p4-prep-p48/`，未提交。按独占约束以本文件交接。token 用量或压缩阈值不可读取，无法精确判断 90%。

**核验。** 沿用 `run-6cvgg1ub`，未重跑。J26 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`；[20 项输入](inputs.sha256) 相对 `prep/`，清单摘要 `03dd4083bd0e34f6cba6d078f1818f392a6d8f54c6e866530c888fea6094ac03`。收尾逐项复核全部吻合；候选中的 P64 最新 `MirrorHall.png`、`MirrorLayers.png` 和 P48 `Artisan.png` 与源文件逐字节相同。

- 既有 C# 9 规则运行每轮 128 项断言通过，接线副本 `Wired.dll` 合编 196 份 C# 源。两次固定输入生成的 `record.csv` 与 `replay.csv` 均 229179 字节、3520 拍，逐字节一致，SHA-256 `dc535b9224603ba1f5c2710b3d3ed85ab5f72b0d485bc3b77a9460f39f2b9f42`。从原表原序摘出 [48 行有事件的帧](events.csv)，含两席各自离队后的重试，完整日志和编译产物仅留临时区。
- 120 Hz；每轮第 60 拍锁印、61 拍预警，61–299 拍可拨镜，300 拍射线，成功破屏 180 拍。单人普通步行第 207 拍拨镜，距射线还余 93 拍；第 889 拍完成。双人 1、0 号席先后拨镜，第 853 拍完成。两者均破左右两屏、命中四次、未受伤。任一席离开后下一轮重排，留席重试各 889 拍完成。
- [用例](Tests/Check.cs) 另验旧印不跟人、双按只认指定席、60/61/299/300 拍边界、方向错、漏拨、超时、站桩失败、清局重试及留印/折返/破屏三练习无结算资格。复验在项目根执行 `python -B -X utf8 .agents/plans/p4/prep/P48/verify.py`，需 .NET 8、Pillow 及本机托管引用；每次建独立副本。`--rules` 仅跑规则和重放。J26 验证副本使用 P30 数据目录补丁并保留旧归乡回调，再接 P57、P56、P48；不将夹具补丁带入正式版本。

**合流。** V15-Join 在已接 P56 摆渡牌与 P57 事务的新临时副本执行 `python -B -X utf8 .agents/plans/p4/prep/P48/install.py .agents/tmp/p4-v15-join/Project` 一次。脚本装入四份源码、三张 PNG 和导入信息；不重复安装 P64。摹影匠 [原创源](Art/artisan.py)、[索引](Art/Artisan.json)、[剪影与姿势](Art/Silhouettes.png) 已看图，核过 8 格独立像素摘要、透明边界与 21 个不透明色。每格 80×88，脚锚 (40,82)，馆内脚点 (320,184)；P64 [地图和双席对照](../P64/progress.md) 与 `MirrorHallMap` 同坐标。

1. `RegisterMirror` 注册 `mirror_hall`，`MirrorVisit` 按改键驱动单人，`Eligible` 仅完整胜利为真，走 P57 `FinishSolo`。待写时走原事务重试。练习不发奖。
2. P49、P50 输入清单均已锁定同一份 `MirrorRun.cs`、`MirrorFrame.cs`。双人由 P49 房主独占 `MirrorRun.Step`，`M4Game.MirrorPairPanel.Draw` 只画快照。双人凭据交 P49；实机验证前维持独立房型关闭。
3. 单人 `OnMirrorTick(id, frame)` 和双席快照供 P50 只读采样；按局、`Attempt` 和固定席分记录，重试给 P50 换局号。合流时先接 P50 再贴 P69，双人由面板消费最近事件。本站点不发远征份数。

**待验证与回退。** 本包未验证 V14/V15 同版合流、真实存档、P49/50/69 整体联调、Unity/Player、实体双机或真人操作。失败弃用本次副本，恢复 V14 和迁前档，不反贴已改工程。
