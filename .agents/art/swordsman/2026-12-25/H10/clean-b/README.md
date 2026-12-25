# H10 · 回风守 B1 清稿

2026-12-25 · 路径 `.agents/art/swordsman/2026-12-25/H10/clean-b/` · H7 B1 头部（只读继承） / H7 B 动作笔法、着色和靴裤素材（只读对照） / H10 真实 410 ms 骨架时序（只读数据）。

[六姿势 2×](phases.png) · [原尺寸姿势条](native.png) · [原速像素回放](real.gif) · [四倍慢放](slow.gif) · [原速双向](left-right.gif) · [双向剪影](left-right.png) · [邻帧差](onion.png) · [五件交接锚点](anchors.json) · [逐帧测点/哈希](checks.json) · [五件回读校验](source/check.py)

按 H10 原表完成立剑抢挡、双脚支撑持守、卸力低持；人物仍为用户已选 H7/v02/B 近 90° 侧身，不沿用 3D 贴图。头与表情复用 `../H7/v02/B1/pixel/` 已可读版本，仅作刚体位移；未改变造型或回画头像。B 的五件布局作基准，自绘逐帧躯干/双臂/双手/剑/腿/裤褶，保留 H7 5件角色接口。半侧脸右移、屈肘贴身，主动为竖刃留空。

| 时间 | 判定 | 动作 |
| ---: | --- | --- |
| 0–150 ms | 仅前 150 ms 可精准挡 | 持续抬刃、双手沿柄平滑挪向身前，80 ms 刀身仰角 85°。 |
| 150–310 ms | 基础格挡 | 后肘收拢、剑身立在脸右侧前方；持守姿 270/310 ms 一致，判定仅由段时钟切换。 |
| 310–410 ms | 无防护收招 | 肩肘松开、双手降回低持，刃轴由 79° 过渡到 26°。 |
| 410 ms | 0 ms 交接 | 低持口，无额外动画帧时长；接下一个动作由主会话映射。 |

像素画布 256×192，32 PPU、pivot (128,192)、root_offset (0,0)、靴底下缘 y=179/180。五层 `Head`、`Expression`、`UpperBody`、`LowerBody`、`Weapon`，透明边只有 alpha 0/255。每姿交原尺寸全帧、五张完整独立件、五张逐层可见蒙版；灰显或特效未合入全帧。整套帧从 0 到 390 ms 共 17 个计时姿，另外交 410 ms 零时交接口。

## F1 挂点与判定时钟

`anchors.json` 每帧记录 `measured.Grip_Main/Grip_Off/Pommel/Guard/Tip`，位置为 canvas 像素索引，坐标 x→右、y→下。朝左时请镜像像素坐标 `x'=255-x`；不改 root。双手握接触优先按这些点定位。F1 护盾只随 `perfect`、`guard` 段显示：按运行时 `SegmentId + ActionProgress` 走表，不按 GIF 图格编号；310 ms 收招段已经不格挡。`PerfectBlocked`/`Blocked` 发生时，格挡反馈交 F2，动作本身不画火花、刀弧或灰尘。270 与 310 ms 姿势像素完全相同，但不可在 310 ms 延续盾光。空挡时若读到 `PerfectBlocked` 以外的 `Guard` 画面应切源代码段状态，不能拿视觉帧数推断判定。

## 复核结果

运行 `python -B .agents/art/swordsman/2026-12-25/H10/clean-b/source/check.py`，输出：`18 poses; 5+5 parts/masks each; 410 ms; max anchor delta 0.6430 px; five GIF clocks verified`。校验的是已保存 PNG 和 GIF：逐张双线性无损整帧等值重组 `0 px`、除 Expression 外各件封闭透明洞 0 px、单二值 alpha、剑尖/护手/剑墩轴线完整、双手与柄接触覆盖、刃与头部留开、站立轮廓底部地板、镜像左右独立帧可回放。GIF 合并相同画面后 16 个储存帧，原速累计 410 ms、慢放 1640 ms；`frames.csv` 仍保留 17 个有时长的姿势点和 410 ms 零时长交接点。实际源段时间从 `Config/Animation.csv` 读回并匹配 150+160+100 ms。

文件 `pixel/<ms>.png`、`pixel/<ms>/{Head,Expression,UpperBody,LowerBody,Weapon}.png` 与 `pixel/<ms>/masks/` 均为 256×192 RGBA 真透明图。可编辑绘图逻辑、锚点、尺寸量表、生成器和保存态校验在 `source/`。输入时序、B 身体件、五色排、B1 头与表情以及动画帧时间均在 `checks.json` 记录 SHA-256。制作时只调用 Python 3 / Pillow 13 与系统字体，没有新增依赖、付费或外部素材。

## 待主会话验收

本包是 H10 清稿候选，不是像素动画已接进 Unity 的声明。人体剪影和面部与 H7 B1 的人工最终通过仍由主会话负责。H7 B1 耳前鬓角在本任务中只作为既有正确头像读取，没有改样。左右动作只演示 `Facing` 镜像，没制作转身，也没给连续插值权；两帧之间由离散绘图保持挂点附近，按播表选择，不新增每帧技能时长。单手待机进出、实际战斗内发光和最终调色由上游接入质检。无项目运行时、输入或脚本改动；未提交 Git。
