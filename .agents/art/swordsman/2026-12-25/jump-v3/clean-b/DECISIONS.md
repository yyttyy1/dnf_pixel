# H5 · 角色单跳，B1 像素清稿候选

Deliverable character · 本项目原有 Python / Pillow 像素分件；参照 pixelcore 的角色视图、分色、原倍与放大检查方法，服从既有源稿、调色和文件约定。

Anchor ../../H7/v02/B1/pixel/315.png

FRAME 256×192，32 PPU，1 px 细边，1×/4× 最近邻。脚下锚 (128,180)，纹理底中 (128,192)。

OPENING VIEW 右向，单手握剑，右腿在后，左膝领跳。接地时最高发尖 y=50，鞋底下界 y=180/179，130/72 ≈ 1.81 头身。

INPUT jump-v3 的 skeleton.json、samples.csv 和 ticks.csv 管时间、姿势、剑轴和地面；H7/v02/B1 管头、眼和鬓角；B 的 vest、belt、鞋和母色盘管服装。原 3D 头身及转面由侧身像素稿替代。

VIEWS 近 90° 侧身、单眼，右向为源，翻向规则走已有 facing。

CELLS 36 个 20 ms 采样点，最后零时长；保留前膝亮边、近肘转折、手柄，刀尖不裁。顶点原地帧不含跳高。

PARTS Head / Expression / UpperBody / LowerBody / Weapon，按可见蒙版试合；握手盖柄，近臂盖腰，远臂入背心后，肩颈入头后，腰带压衣摆。

LOOPS 0–560 ms 一次；560–700 ms 停步才做可中断回正，首尾同姿。MOTION 仅回放在规则脚底上减一次 48 sin(πt/560)，保留固定地影；移动跳采 6 路 120 Hz 实测表。

PALETTE H7/v02/palette.csv，沿用 9 色阶家族，分件仅二值 Alpha。

FORMAT 原生 RGBA、分层蒙版、源稿、锚点、原速与慢放、接地叠图。BANNED 无刀光、无空中攻击、无外部游戏素材。QA 近眼与鬓角、肘膝、握点、脚底、刀尖、位移、重组、闭合。
