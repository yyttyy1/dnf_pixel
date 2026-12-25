Deliverable character
Anchor none

FRAME 256×192，32 PPU，pivot (128,192)，靴底下缘约 180。1× 战斗与 0.44× 镇用 Point 同帧。双握中心附近 5 px 保持原色。
OPENING VIEW H4 右脚接触；近臂披蓝灰喇叭袖，双边米白锁口；宽背短槽剑刃铜金嵌条。横挥时刃面翻平。
INPUT 只读 B1-recovery/H4–H9、H10/clean-b 的 5+5 图层、关节与原时钟。H4 没有肩点，按原始近臂像素与肘点偏移（−5,−9）推定。按工程手绘帧规范使用 Pillow 1× 编辑与验收，不重建 WebGL 骨架。
VIEWS 右视主稿；左视整格 x→255−x，换件顺序：原装 / 宽袖 / 宽刃 / 双换。
CELLS H4 0–430、H7 0–520 含零时长出口；走路完整 440 ms，攻击 520 ms，249 ms 仅命中加 70 ms。补测 H5 H6 H8 H9 H10。
PARTS Head Expression UpperBody LowerBody Weapon。换肩肘之间的袖，手、柄、银腕甲与头脸留原遮挡；换护手前方的刃身，剑尖原位，透视极短帧收回宽度。
LOOPS 原速与 4 倍慢放，沿用 B1 逐帧时长，不新加位移、跳高、转身或刀光。
MOTION 上臂从肩转到肘，袖口随之动，按近臂下垂补量；剑刃宽度按投影视角收窄。
PALETTE H7/v02/palette.csv 原色阶，加古铜与亮金两色，轮廓 1 px，暗面用原衣料和钢灰。
FORMAT PNG 分层增量、可见蒙版、逐姿校验、并排静图、动图、邻帧叠图。BANNED 不碰通过的 v05、游戏和上游。QA 头脸、颈腰、旧接缝、双握、剑柄剑尖、缩小后读性。
