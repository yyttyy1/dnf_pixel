# C3 逆潮裂谷 · 潮尺滩 / 逆潮闸心

2026-12-26 上海，策划 4.0 第 13 组自选定稿。核对 `CampaignTables.cs` 及 `regions/nodes.csv` 后与主会话、court 组确认：**C3 是 rift_vale，C4 是 moon_court**。

| 场次 | Unity Resources 路径 | 预览 · 分层母稿 | 脚点区平均灰度 ± 标准差 |
|---|---|---|---|
| C3-01 / 02 / 03 | `P4/rift/field` | [潮尺滩](field.png) · [7 层](field.ora) | 163.34 ± 7.34 |
| C3-04 | `P4/rift/boss` | [逆潮闸心](boss.png) · [6 层](boss.ora) | 145.25 ± 6.70 |

仅复制 [Resources/P4/rift/](Resources/P4/rift/) 两张成图。各 1 帧，全不透明 RGBA 1194×672，中心 pivot，32 PPU，Point、无压缩、无 mipmap；`CombatSliceView.SetBackdrop` 排序 -100。两条干岸和汲能圈由 `RiftCues` 叠加，底图不编码状态。仅供比尺的 [预警对位](review.png) 用自有 IdleV2、34 px 干岸及预警近似色，圈半径与摆位仅示意，不是实机帧。

原创构图与离散调色；使用仓库 `S1/source/paint.py` 笔刷，未引入外部图片。复现：根目录 `python -B .agents/plans/p4/rift/draw.py`，再 `python -B .agents/plans/p4/rift/review.py`（Python 3.13、Pillow 13；会覆盖同名输出，修图前另存）。母稿 597×336 整倍放大；解包重合成与运行 PNG 逐像素一致，包含脚下投影的 `[36,1158) × [417,589)` 与独立石面一致。[哈希与读数](checks.json)。

`node .agents/skills/pixelcore/scripts/look.mjs .agents/plans/p4/rift/Resources/P4/rift/field.png .agents/plans/p4/rift/Resources/P4/rift/boss.png --calm`：24/24 通过。pixelcore 仅采用静帧规划与离线图像检查；没有 WebGL 页面，`round.mjs --handover --early` 提示 no round yet，未作 WebGL 验收。未运行 Unity 或 Player，接入及实机观感由主会话核对。token 用量或压缩阈值不可读取，无法精确判断 90%。
