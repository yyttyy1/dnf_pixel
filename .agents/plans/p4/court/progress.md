# 月痕深庭 · 战场底图

2026-12-26 上海。核对 `m4/regions/nodes.csv` 与 `CourtCues.cs`，深庭实际在 **C4**。本轮自主定稿，普通战采用暮色月晷外廊，首领战采用蓝夜晷心深庭。见 [半尺预览](preview.png)。

| 战斗 | Resources.Load<Texture2D> | 画面 | 脚区灰度范围 / 标准差 |
|---|---|---|---|
| C4-01、02、03 | `P4/court/field` | [暖月外廊](Resources/P4/court/field.png) | 84–117 / 6.48 |
| C4-04 | `P4/court/boss` | [冷月晷心](Resources/P4/court/boss.png) | 76–104 / 4.77 |

每张 1194×672、RGB 不透明单帧、中心锚点、32 PPU、Point，禁压缩、mip、NPOT 缩放。下层背景仅作装饰，无敌技信息。首领庭心的星盘位于可行走区上方，前后两道金边位于脚区之外，避免与镜墙及破绽提示混淆。主会话接 `CombatSliceView.SetBackdrop`。

原创构图和素材源：[设计](DECISIONS.md) · [分层草案](brief.json) · [绘制脚本](paint.py)。`python -B .agents/plans/p4/court/paint.py`，使用 Pillow 13。已实测重绘两张图像素一致、每个 2×2 色块完整、脚区 x68–1126/y424–582 灰度标准差低于 9；已看整图和缩略图并调整月晕、花坛、庭心轮廓。pixelcore 仅为分层构图参考，plan-check 通过；本机 Edge 启动即退出，未能完成其 WebGL 灯光截图与 round，终图使用独立的 Pillow 离线绘制和像素检查。Unity 场内、镜墙提示及真人体验由主会话接入后再验。

token 用量或压缩阈值不可读取，无法精确判断 90%。
