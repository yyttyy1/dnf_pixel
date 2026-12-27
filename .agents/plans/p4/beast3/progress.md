# C3 逆潮裂谷怪物 · 2026-12-26 上海

[一倍关键姿势](frames.png)　[全帧对照动图](actions.gif)　[图集与校验值](sheets.json)　[设计](DECISIONS.md)

汲能桩浮瓣数量区分浅滩、深滩。守堤者先举起左槌，随后后鳃喷水突进。逆潮司闸的青闪先收臂再向前拍，回流双臂托珠再压地；半血后双侧闸扇破开、角分叉、手甲长鳍。受创垂头闭眼。原画、动作与绘制程序自制，未使用外部贴图。动图按每格 100 ms 同步比较，游戏按实际状态时间播放。

`Resources/P4/beast3/` 中的 7 张透明 PNG 与 `monsters/Runtime/EnemyPose.cs` 路径、变招后缀一致。8 列 × 6 行，自顶到下为 idle / move / warning / active / recover / stagger，面左。小怪 128²、首领 256×224，PPU32、Point、无压缩、NPOT 不缩放，pivot=(0.5,12/帧高)。基础名 `rift_siphon`、`rift_warden`、`rift_lockmaster`；深滩桩追加 `_flood`；司闸先按二阶段追加 `_p2`，再按回流追加 `_reflux`。跟随现有模拟时钟，图内不带地影、范围或命中判定。最高分别 110 / 98 / 193px，已通知 boss3 避免标牌遮挡。

在工程根执行 `python -B -X utf8 .agents/plans/p4/beast3/source/export.py`（Python、Pillow；预览文字用本机微软雅黑）。实测 336 格非空、均未裁边、每格下沿准确落在 y=116 或 212、各段相邻帧不重复。已实看一倍对照和局部放大；Unity 合流、游戏实速和预警遮挡实机验证交主会话。仅改独占包，无共享文件或 Git 写入。token 用量或压缩阈值不可读取，无法精确判断 90%。
