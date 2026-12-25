# H10 · 2026-12-25 · 回风守清稿候选待主会话验收

无特效动作与真实规则跟踪仍可从 [H10 原始说明](README.md)、[原速](guard.gif)、[慢放](slow.gif)、[时序姿势条](poses.png)、[左右剪影](silhouettes.png)、[去头俯视](views.png) 和 [实测 tick 表](ticks.csv) 复查。原动作副本 `.blend` 对 411 个逐毫秒样本验证持柄、脚支撑与指定网格相交；120 Hz 规则演练中正面精准/基础、背向、末段收招和过程中翻向均符合代码判定。

像素清稿在 [clean-b/README.md](clean-b/README.md)，交接图 [无特效阶段稿](clean-b/phases.png)、[原尺寸稿](clean-b/native.png)、[原速像素回放](clean-b/real.gif)、[四倍慢放](clean-b/slow.gif)、[双向剪影](clean-b/left-right.png)、[邻帧差](clean-b/onion.png)、[F1 时序/握点](clean-b/anchors.json) 和 [保存文件校验](clean-b/checks.json)。采用 H7/v02/B1 头与 B 笔法、复用 H10 判定时钟，时间为精准 150 ms、基础 160 ms、无防护收招 100 ms，另有 410 ms 的零时长交接。270 ms 与 310 ms 人形同帧，盾光只能依据段状态切断。

独立检查结果：18 个 pose，每姿五件加五张可见蒙版；全画布和每帧 PNG 的 alpha 只有 0/255；逐帧五件重组差异 0 px；剑柄、护手、剑墩、刃尖连续，双手触柄，头刃留距；播放五份 GIF 时序合计原速 410 ms、慢速 1640 ms；最大剑锚点取整偏差 0.6430 px。重跑见 `clean-b/source/check.py`。

F1 使用 `clean-b/anchors.json` 的 `measured.Guard/Tip/Grip_Main/Grip_Off/Pommel`，像素图为 `clean-b/pixel/<ms>.png`，分件和蒙版为同名帧目录下五个部分。主会话仍需人工确认绘画和决定能否接入。此次未改 `Assets/`、Unity、Config 或共享脚本，未安装付费，不提交 Git。token 用量或压缩阈值不可读取，无法精确判断 90%。
