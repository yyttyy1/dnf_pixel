# 策划 4.0 · 回声铜矿战场

2026-12-26 上海。分工 11 mine 自主定稿，供主会话合流。只复制 `Resources/` 内容。[两图预览](preview.png) · [角色与预警离线试摆](lanes.png)。

| 关卡 | Resources.Load&lt;Texture2D&gt; 路径 | 编辑层 |
|---|---|---|
| C2-01 至 C2-03 | [P4/mine/field](Resources/P4/mine/field.png) | [提升井 · 第七盏灯](field.aseprite) |
| C2-04 | [P4/mine/boss](Resources/P4/mine/boss.png) | [铜轨中枢](boss.aseprite) |

每图 1194×672，单帧不透明，中心 pivot，32 PPU，Point，无压缩与 mipmap，背景层 -100。`echo_mine` 由遭遇节点决定。吊笼、班灯、传动轮、压力表均为静态背景；第七盏暗灯仅是美术线索，不读取或改变隐藏任务状态。无烘焙角色、按钮或攻击提示。

基于项目自有 `.agents/art/production-v1/S2/draw.py` 的石板、齿轮笔法及 Aseprite 输出器，重绘蓝灰矿脉、旧木井架、铜管、矿车及中枢机件，原生像素网格 597×336，最近邻 ×2。`python -B .agents/plans/p4/mine/draw.py` 可从固定种子重建两图和分层文件，会覆盖同名稿；手修请先另存。

`python -B .agents/plans/p4/mine/check.py` 已验证：各 10 层，解压合成与 PNG 像素一致；X 68–1126、Y 424–582 地板全不透明、上层无侵入，灰度标准差分别 7.70 / 7.53（0–255）。三档深度试摆用项目 IdleV2、M4 `combat-c2` 和 `CombatSliceView` 的预警尺寸，色彩和示意位置不代表实机帧。`node .agents/skills/pixelcore/scripts/look.mjs .agents/plans/p4/mine/Resources/P4/mine/field.png .agents/plans/p4/mine/Resources/P4/mine/boss.png --calm` 24/24 通过；147 / 108 色。未开 Unity、Player 或 Aseprite 编辑器，实际场景切换和真人试玩待合流。token 用量或压缩阈值不可读取，无法精确判断 90%。
