# 来源及复用

A 铃芽、B 烛笺为本轮独立设计的可玩角色备选。发束、服装、表情、法器、双叶铃灵和纸灯灵均用本包 source/model.py 的局部像素坐标与色阶绘制，无 NPC 拼件或外部游戏图。项目参考指纹见 inputs.json（相对 .agents/art）。

- swordsman/2026-12-25/H11：参考五件、可见蒙版及试摆工艺；H7/v02/B1：参考短鬓层次、厚薄边线、色块；H7/v02/palette.csv：沿用暖肤色阶及部分明色。按 .agents/skills/pixelcore/references/characters.md 的关节深度、持物、四向、原倍与轮廓检查方法，沿用 H11 的 Pillow 工作流。
- motion-link-v01/frames/i00.png 是身高和脚底基准，只进对照及场景预览。maps/dusk-town-rework-v1/production-a/ 下的 districts-v02/world.png 只作预览底；nav-v02/walk-broken.png 核对可站位置；stroll-v02/src/game.js 提供坐标、阴影和采样规则。
- 预览文字使用系统微软雅黑，不打包字体。Python 3 + 本机 Pillow 13，未安装软件。模型为二维像素关节与前后遮挡分层，不含 Blender 三维文件。

## 改姿与出图

双案的 A/A.ora、B/B.ora 为最终可编辑分层静态图，图层名以五件或独立契灵、光点分组标识。关节模型的源是 source/model.py，入口 frame('A') / frame('B')，返回图像、从后到前的绘图片层与绝对关节点。角度写在 source/pose.json，0 为该视角基础姿势，正值顺时针。near / far 分近远肢体；Shoulder 旋转带动肘和手，Elbow 带手，nearHand 控制法器在掌心的转角；Hip、Knee 带动脚踝；neck 带头发、脸与表情。足底位置随腿部姿态改变；大幅摆姿需要重校接地、遮挡和末级精修。全套重导命令：在包根执行 python -B source/build.py，需原项目参考与 Windows 字体；重导会替换包内派生图与 ORA，请先另存手改文件。只用模型不依赖其他项目图片，可在 source 中运行：

    from model import frame, default_pose
    p = default_pose('B','idle')
    p['nearElbow'] = 8
    image, layers, joints = frame('B',pose=p)

A、B 文件夹中 front / idle / side / back 共用 256×192 画布、32 PPU，左上为原点，画布底中 (128,192)，靴底排他边 180 / 179，平均脚点 (128,179.5)。每向含 Head、Expression、UpperBody、LowerBody、Weapon 原件，用各自 masks 下的灰度图作可见 Alpha 再叠加得到 Full。idle 另有 Spirit、FX 和含二者的 Street；-4x 为最近邻。每个 anchors.json 记录关节与层序。背面表情层按设计为空。source/build.py 会校验标准站姿的接地、持物与身高，修改这些条件后按新设计调整相应断言。
