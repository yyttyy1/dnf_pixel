# C3 · 红发召唤师（收窄轮廓、左手自然下垂，候选）

2026-12-26 · C2 的外扩双辫改为向内收的双辫，收窄泡袖、裙摆、靴距。左手微曲垂在裙侧，右手倒持星钥。星团兔独立悬浮，不随左手移动。原大宽度 C2 → C3：头发 84 → 52、上身含双手 62 → 33、下身 38 → 28、人物含法器 96 → 55、含契灵光点 134 → 81 px。剑士含剑宽 57 px。身高仍为 82 / 108 px，镇内 36 / 48 px。实看后修正兔耳与发梢间距和眼睛采样。未选稿。

C3.ora 为站街分层源；source/model.py 是二维像素关节模型，非 3D。延用原 A/B 自绘画笔、关节与导出方法，按 pixelcore 角色规范重新画 C。修改 source/pose.json 的肩肘、手、髋膝和 neck 角度可摆姿。单用模型时，在 source 下导入 model，调用 model.frame() 得到合成、图层、关节。原项目内运行 python -B C3/source/build.py 会覆盖 C 的派生图及 ORA；手改前另存。依赖 Python、Pillow、预览用微软雅黑和项目参考。

front / idle / side / back 每向含五件、可见蒙版 masks、Full.png 与 4x、anchors.json。idle/Street.png 加独立 Spirit、FX。256×192，32 PPU，底中 (128,192)，街道脚点 (128,179.5)，握点 (116,157)，左手 (141,156)。验证见 checks.json。来源指纹见 inputs.json：H11、H7/v02/B1 参考分件、色阶；motion-link-v01 i00、districts-v02/world、nav-v02、stroll-v02 仅用于对照、通行和镇内试摆。独立静帧，未做动作或技能。

token 用量或压缩阈值不可读取，无法精确判断 90%。
