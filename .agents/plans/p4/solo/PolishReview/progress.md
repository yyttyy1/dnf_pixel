# 剑士画面精修 · 同位实机对照

旧版取 `Builds/暮铃镇-战斗三案实录-20261228-150135/画面评估/`，原始第四章 `p4-battlefilm/take-2zhxyk8_` 和练习 `p4-battlestudio/take-ka1ocnur`。已核原始 0 基 #142 与「破势命中」RGB 全等，破势扫中两名敌人，合计掉血 460，连击从 2 变为 3。旧 #782、#1002、#1338 分别为 A/B/C 三次 62 普攻，#44/#348 均为待机。旧南门/冒险册取自 `A-site/A-book`，首战预警/伤害/界面/结算对应 `fresh-C1-01-warn/combo-C/slots-7-A/clear`，各原图哈希已核实。

根目录运行 `python -B -X utf8 .agents/plans/p4/solo/PolishReview/review.py <PolishFilm采集目录> <PolishStudio采集目录> <PolishQA采集目录>`。仅接受三组 raw 摘要相同的新采集。默认输出在 `.agents/tmp/polish-review/review-*/site/`，先目视核实数字局部裁切、四个时刻与前后姿态，最后加 `--publish` 创建一次独立 `Builds/暮铃镇-画面精修对照-<上海时间>/`。输出包含实机对照页、无声同步开场 210 帧、命中原图和对照、数字局部与三色、练习连帧、首战及城镇实拍。记录 `report.json` 包含时序、裁切、解码差值和文件摘要。未获得新实拍前不产出成片。

旧采集跳字时间与战斗时间未统一，跨版本只对照位置、字形与配色，起落节奏只看新采集。验收限实际采集画面，不判断真人手感。token 用量或压缩阈值不可读取，无法精确判断 90%。项目交接由主会话统一维护。
