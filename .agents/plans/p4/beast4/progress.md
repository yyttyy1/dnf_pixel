# 月痕深庭 · 三名敌人的战斗动作

2026-12-26，策划 4.0 角色组自定稿。[读招图](poses.png) · [四列动画](cast.gif) · [造型设计](DECISIONS.md) · [逐表校验](validation.json)。动态板从左到右为月镜影、复写吏、守晷人一相、二相，按既有技能时长播放，GIF 10 ms 量化且插入待机，不能替代战斗回放。

`Resources/P4/beast4/` 共 8 张直出 RGBA，32 PPU，Point、无压缩、不开 mip、不缩放。每表 8 列 × 6 行，左上起逐行 `idle / move / warning / active / recover / stagger`。面左，反向水平翻转，脚底锚点 `(宽/2,12)`（Unity 左下原点）。小怪单格 128×128，首领 256×224，最长边 2048。无烘焙地影、范围提示或判定，沿用 `CourtCues`。`monsters/Runtime/EnemyPose.cs` 已按实例缓存上次招式，恢复期间不会因 `CurrentAttack` 清空而误换表。

| 怪物 | 表名（不含扩展名） | 玩家能从动作读到的机会 |
|---|---|---|
| 月镜影 | `court_mirror` | 瓷猫举镜蓄光，正面受护；映月后横收铜镜，正面可进。 |
| 复写吏 | `court_scribe` | 鹭首书吏挥双笔，笔锋落地前可打断；被截时笔杆反翘。 |
| 守晷人一相 | `court_keeper` / `_drain` / `_seal` | 分昼弧举针、汲能翻转漏斗、封时镜双手分闸合拢；第三招后跪伏、露出青核。 |
| 守晷人二相 | `court_keeper_p2_seal` / `court_keeper_p2_drain` / `court_keeper_p2` | 半血后冠角翻起，晷盘崩成十二段，按逆序读招；弧斩结束露核。 |

参考方向：[手动游走和引怪](https://dnf.17173.com/content/11242021/090145873.shtml)、[纳波尔的可见反制时机](https://www.dfoneople.com/news/updates/4537/Content)、[狄瑞吉的阶段破绽](https://www.dfoneople.com/news/notices/4795/Developer%27s-Note---APR-21-Update)。提取的是预备动作、反制点和命中后破绽的区分；图像、骨架与动作均由 [make.py](make.py) 自行绘制。该组只改表现，不声称新增机制。

复建 `python -B .agents/plans/p4/beast4/make.py`，再运行 `python -B .agents/plans/p4/beast4/check.py`。以 B 的 `CombatConfig` 校验 3 人 5 招；384 格均非空，底部恰空 12 px，四周至少 2 px，Alpha 只有 0/255，每行 8 格独立，跨表复用待机、移动和受击后共 286 种画面。六种首领末段蓄力剪影两两比较，最大交并比 0.831。已目检明暗背景与技能轮廓。集成后仍需验证 Unity 导入、头顶文字遮挡与实战可读性；未启动编辑器、未改共享文件。token 用量或压缩阈值不可读取，无法精确判断 90%。
