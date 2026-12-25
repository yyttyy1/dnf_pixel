# H7 / B · 横斩侧身造型单帧

Deliverable character · 在项目原有 Python 像素工作稿上作图，输出五件 PNG 与可见蒙版。

Anchor ../pixel/315.png（只沿用 v05 坐标与 A 稿武器，重新绘制大头及短圆四肢）。

FRAME 256×192，32 PPU，原色表，1×、4× 最近邻对比，双手间留 1 px 露柄。

OPENING VIEW 两张并排对准同一地脚和剑线，近眼只露一只，银扣位于耳朵上方。

INPUT 动作取 v05 315 ms，白发、蓝眼、背心与银扣取原创母版身份；仅凭视频组的头占比与五官密度记录取舍。

VIEWS 右向近 90° 侧身，头高 72 px，脚到发顶 130 px，后脑圆起、发束向后分叉。随动方向依照现有帧。

CELLS 仅一个 256×192 格；发顶 y50，下巴下边界 y122，脚底 y180 / y179，剑轴 y135。

PARTS Head / Expression / UpperBody / LowerBody / Weapon，腰带盖衣摆、双手盖剑柄，按 A 的槽位顺序导出。

LOOPS 无。MOTION none: still，锁定 315 ms。

PALETTE 沿用 ../palette.csv 的白紫、肤橙、灰蓝、藏蓝、银钢等 9 组，短竖眼保留深蓝与单处高光。

FORMAT 真透明 PNG，独立 1× / 4× 预览。BANNED：素材复制、缩放 A 的头、扩帧。QA：发顶、单眼、肘膝、双手、脚底、剑轴、重组。
