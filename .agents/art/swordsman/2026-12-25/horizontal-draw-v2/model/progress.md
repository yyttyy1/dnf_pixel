# 2026-12-25｜剑士 V03 静态模型复核

入口：[复核板](v03/review.png) · [新版建模与摆姿提示词](v03/model-prompt.md) · [后台实测](v03/readback.json) · [原始校准数据](v03/calibration.json)。本版接替旧 v2 提示词中的单手起势、回待机和错误的鞋底标尺。现有工程未重建，母版、骨架、关节、握点和主相机均未改写。

**本版边界**：`v03/hero-master-v03.blend` 是单手待机造型母版，`v03/hero-master-v03.glb` 是带静态蒙皮的交换文件。`v03/low-finish-v03.blend` 只校准双握与腰腹高度，剑向前，**不是实际 520 ms 末帧**。动作组另做 0 ms 自身左侧双握、剑尖朝后，旋腰水平扫出，249 ms 命中后继续斩过身体，520 ms 向自身右侧 **+100°** 低位水平收刀（起始正前 0°，右正）。全程不画特效。此处未验动作曲线、动态穿插、用户认可、五层像素清稿或 Unity 接入。

## 复核结果

| 检查对象 | 实测与结论 |
|---|---|
| 两份 `.blend` | 本机 Blender 5.3.1 分别重开。各 1 骨架、42 骨、140 网格、10,492 顶点，逐个顶点只有指定骨权重 1。四条双段 IK 目标、pole、禁拉伸均通过。各取 28 锚点，与校准表最大距离 <0.000008。 |
| 待机原图 | 读回项目 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png`，SHA-256 与校准表一致。近鞋、远鞋、剑尖目标下边界 116 / 115 / 120，实际为鞋底网格极值 116.625 / 115.581、Tip 骨中心 119.500，三项均在 1 px 内。剑尖最低、非脚底。模型的眼形、下巴、腕部与原画仍有轮廓差异，待美术选择。 |
| 双握静态姿势 | 右、左掌心至握点分别偏 0.001659 / 0.001688，握距 8.000007，实体剑轴长 80.000001，剑最低 Z=28.9944，两鞋底距地 <0.000005。握点中点比胸骨低 15。主视刃线 0° 是屏幕倾角，不是动作方位；近腕会遮住副手，需对照去头俯视图。 |
| GLB 二进制 | 1,119,348 字节，1 skin、42 关节、140 网格、140 个带网格的节点、26 材质，未带动画。逐个核对 20,472 条顶点 JOINTS/WEIGHTS 与绑定骨和分组；42 个绑定矩阵与逆矩阵乘积相对单位阵最大绝对误差 0.00002027。 |
| 两次导回 | 默认导入场景共 141 个网格；关闭骨形后 140。两次角色均 140 个、20,472 个带权顶点，42 骨头部相对原绑定姿势最大偏差 0.00002488，28 锚点最大偏差 0.00009465。GLB 没有 Blender IK。 |

## 异常处理

- 额外对象 `Icosphere`：原 GLB 无此节点。Blender 5.3.1 自带 `io_scene_gltf2/blender/imp/node.py` 的 `armature_display` 在默认模式建立显示球，`create_bones` 为骨赋 `custom_shape`。实际 42 根骨全引用同一对象，它无顶点组、无修改器，仅在视口和渲染均隐藏的 `glTF_not_exported` 集合。`disable_bone_shape=True` 再导入时消失。检查器按实际引用、隐藏集合和无绑定判别，未按名字放行。原 GLB 无多余角色网格。
- GLB 导回时 Blender 重设叶骨显示长度，左右 `Hand` 尾端视觉长度均约 18，不能直接当掌心。检查器用导入的腕根、手骨方向和母版原长重建掌心；`.blend` 直接读真实骨尾。需要精确摆姿请使用 `.blend`。
- 原六张局部图目标不在取景框内，腕图全透明。`v03/detail_views.py` 只在后台内存里将六台局部检查相机对准右侧关节，重出六张 `detail-*.png`；[中心点记录](v03/detail-centers.json) 各为 `(0.5,0.5)` 附近。原 `.blend` 内特写相机仍保留旧值，重出特写使用此脚本。主视、侧视、俯视未调整。

## 复现

从 `D:\dnf` 用 PowerShell 分别执行（本轮三项退出码均 0），无需重跑 `build.py`：

```powershell
$v03 = '.agents/art/swordsman/2026-12-25/horizontal-draw-v2/model/v03'
& 'D:/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python "$v03/check.py"
& 'D:/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python "$v03/detail_views.py"
python "$v03/review.py"
```

模型组写入仅限 `horizontal-draw-v2/model/`。分支 master，接手时 HEAD `ffbfc53`，未提交。阶段信息交主会话汇总；token 用量或压缩阈值不可读取，无法精确判断 90%。
