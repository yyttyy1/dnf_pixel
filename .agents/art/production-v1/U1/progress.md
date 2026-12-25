# U1.1 · 2026-12-25

**隔离交付完成，待审图。U2–U5、I1/I2 可以同时开工。** [只读接口](CONTRACT.md) · [尺寸、色板与九切数据](ui.json) · [4 倍原件](checks/pixels-4x.png) · [六态、极值、长键](checks/states-1280x720.png) · [修桥确认](checks/repair-1280x720.png) · [四 HUD 盘点、字体许可与使用](README.md)。

`png/` 18 张无字 RGBA 单件，`source/` 3 个可编辑源。13 张九切 + 5 个独立部件，含额外铜铃、选中箭头。`source/kit.py` 中 `nine('button-normal',(150,44))` 可直接给离线样图使用。U3/U4 请以 `png/selected.png`（源 8²，展示 16²）代替现有 M2/M3 中的 U+25B6；本机主字体 683 个字符仅缺此符号。U2 调整 27、30 宽的旧键帽并避让角色脚下。U4 复用 `production-a/hud-trial` 的固定双位置；未改地图契约。

已执行 `python -B .agents/art/production-v1/U1/source/audit.py`：117 组拉伸、3 种窗口 150 段文案边界及相交检查通过；1280×720、1920×1200、1024×768 均有实排图，另对每种窗口检查 891 种交互提示。检查结果和哈希见 [report.json](checks/report.json)，[逐字符覆盖](checks/glyphs.csv) 随附。下游原件与输入哈希写后复核未变。已实看状态页与修桥样稿；非整数缩放像素粗细略有差异。未接入 Unity，未确认跨平台字体、实机焦点和交互手感。

D:/dnf，master 跟踪 origin/master，仅写本包，未付费、未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；本包阶段记录由本文件承担，全局交接由主会话统一维护。
