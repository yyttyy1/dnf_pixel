# F3 · 五招预警同步 v03

[原速](native.apng) · [锁定](contacts.png) · [打断后](cancel.png) · [逐次时刻与锁定坐标](mapping.json) · [校验记录](audit.json) · [逐刻输入](samples.json)

在项目根运行 `python -B .agents/art/production-v1/F3/sync-v03/sync.py`，需要现有 pwsh、Python/Pillow 和系统微软雅黑。只写本目录。把 enemy-turns 候选 EnemyBrain 与现有战斗、世界、成长源码、两组测试一起编译，测试副本仅新增记录钩子。两份回放逐字对齐上游 after.csv 与 after-bell.csv（忽略换行格式）。候选有轮次推进与预警回调，原工程未接该修正。

- 6700 个敌人快照，23 次预警共 1883 个预警快照；32 次相邻冻结。结束分布 {'Attacking': 17, 'Staggered': 4, 'sampleEnd': 2}，sampleEnd 表示采样先结束，不能当作取消。按 120 Hz 后状态取 WarningProgress，不用绝对时钟推算；仅 Warning && CurrentAttack 激活地标与裂盾/整盾。镜像按图宽减锚点，线按 ChargeAxisY 与锁向截墙，石靶与砸击按 TargetX/Y。五招时长、半径和判定外框对表，624 个双向位置复验。厚度与范围沿用 F3 原图，像素中心误差及实机图层仍需接入时验证。
- near 第 519 刻预警、第 582 刻生效，伤害另算；cross 已绕背但箭头仍向左。phases 第 601 刻破势、第 1183 刻换相均撤标；撞墙第 2065 刻硬直。钟路第 520、313 刻分别中止预警和生效，桥路无铃。预警撤销不会自行派发命中反馈。
- 原速六格按行是巡山、抛石、绕背、砸击、撞墙、破势取消。各自从真实预警首刻开始，每三刻 25 ms 取样，共 1250 ms，角标为本组战斗刻；青十字仅标格内玩家脚点，图标放在检查条。取 S1/S2 原图作为统一底图，专看危险区，不模拟人物、飞石或近墙硬直特效；旧版全场景预览见 [v02](../v02/progress.md)。原速 APNG 逐帧像素与时长回读通过。未接 Unity、未改其他包、未提交。
