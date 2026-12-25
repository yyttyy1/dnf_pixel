# H4 · 纵深与城镇续修 v03 · 2026-12-25

完成，待主会话评审：[上下](depth.gif)、[斜向](diagonal.gif)、[起停转向](turn.gif)、[受阻](block.gif)、[无标记 2×](motion.gif)、[慢放](turn-slow.gif)、[邻帧](onion.png)。说明、接入与复验见 [README](README.md)。

真实 BattleSimulation / TownWalkController 的 23 条路径、3153 次采样见 `controller.csv`、`samples.json`；440 ms 四格、110 ms 一次短换撑，`compensation.csv`、`offsets.csv` 各 10 组方向/场景 × 44 行，10 个闭合接缝通过。原横行包和 v03 母版只读。`rig.json`：1254 次 Blender 实骨架回读，足点最大误差 0.0000148 px，髋踝 34.089 < 35，骨盆 28.6–30。`errors.json`：战斗/城镇纵深的静图鞋跟两格漂移 47.67 / 21.66 px，新方案同足锁点漂移 0 px；分开取整会抖动至 1.414 px。`raster.json`：906 帧实际取样，足点到最近有效像素中心 ≤0.7072 px。合成覆盖不保证被遮挡的单只鞋边稳定。只做固定相机下的显示补偿，非三维统一地面，短步节奏、转身镜像和 0.44 倍细节仍需人工复核；非正式帧，未接入 Unity，未提交 Git。

本包即独占交接，其他工程记录由主会话统一更新。token 用量或压缩阈值不可读取，无法精确判断 90%。
