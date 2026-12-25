## F1 v02 · 分层交付与复验

[帧映射](timing.json) → `actions.X/A/S/D.layers.back` 与 `front` 是相对本目录的两张直通 RGBA 图集路径。逐招使用 `poses[].rect` 的左上角 `[x,y,w,h]` 切两层，256×192、32 PPU、底中 (128,192)。`ms ≤ 动作时间 < ms + hold`，单位毫秒，0.5 ms 精度；`rect=null` 是零时长交接或输入缺失，不作显示。`measured` 是像素下标，`main/off/guard/tip` 是像素中心连续坐标。按 back → 人物 → front 合成，镜像时同步三层；打断立即撤层，顿帧冻结，回风守在 310 ms 撤光。

重建 `python -B .agents/art/production-v1/F1/v02/source/build.py`；只读输入并复验 `python -B .agents/art/production-v1/F1/v02/source/check.py`。检查先独立复算上游指纹，再从磁盘切图，对四个身体可见蒙版及握区查前层遮挡，排除武器遮罩；逐像素重组所有原速、四倍慢放和命中预览。D 没有命中版，比较项为 null。具体时长见 [复验记录](checks.json)。

本次 109 个输入姿势，106 个有时长，3 个零时长；8 张图集，301 个预览帧均与图集重组一致，原预览文件字节无变化。检查口径是四个身体可见蒙版不超出人物 Alpha，并非四者覆盖武器像素。尚未验 Unity、最终镜头和美术观感；角色输入变化后须复跑。仅候选，未提交。
