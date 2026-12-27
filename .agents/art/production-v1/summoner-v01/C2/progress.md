# C2 · 红发召唤师（去围巾）（2026-12-26，候选）

按反馈调整 12 岁的年龄感。石榴红高双辫，铃结、星夹、青绿圆领罩裙、圆头鞋，掌托星团兔，另一手握星钥。头顶到下巴 50 px，总高 82 px，剑士 108 px。已按反馈去掉四向的黄色围巾，缩小胸针，保留 A/B/C，未选稿，未接入工程。实看后收辫梢、改摊掌与侧面持杖、调整缩小后的眼睛和光点。镇内 48/36 px，脚底同线。

C2.ora 为站街分层源；source/model.py 是二维像素关节模型，非 3D。延用原 A/B 自绘画笔、关节与导出方法，按 pixelcore 角色规范重新画 C。修改 source/pose.json 的肩肘、手、髋膝和 neck 角度可摆姿。单用模型时，在 source 下导入 model，调用 model.frame() 得到合成、图层、关节。原项目内运行 python -B C2/source/build.py 会覆盖 C 的派生图及 ORA；手改前另存。依赖 Python、Pillow、预览用微软雅黑和项目参考。

front / idle / side / back 每向含五件、可见蒙版 masks、Full.png 与 4x、anchors.json。idle/Street.png 加独立 Spirit、FX。256×192，32 PPU，底中 (128,192)，街道脚点 (128,179.5)，握点 (107,157)。验证见 checks.json。来源指纹见 inputs.json：H11、H7/v02/B1 参考分件、色阶；motion-link-v01 i00、districts-v02/world、nav-v02、stroll-v02 仅用于对照、通行和镇内试摆。独立静帧，未做动作或技能。

token 用量或压缩阈值不可读取，无法精确判断 90%。
