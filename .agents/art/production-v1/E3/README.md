# E3 · 守钟铸像 / v01 · 2026-12-25 · 离线待审

先看 [三招同屏](review/three.png)、[原速](review/three.gif)、[¼ 速](review/three-slow.gif)、[剪影](review/silhouette.png)、[阶段与硬直](review/states.png)、[邻帧叠图](review/onion.png)（橙前、青后，短线是盾握点至盾尖）。`review/p1_facing.png`、`p2_facing.png` 对比左右待机和行走；各动作各有同名 GIF 和 `-slow.gif`。三招比较从同一时刻起招，短动作结束后显示待机，最后留 300 ms 对照。`draft.png`、`study.png` 是早期试样，验收以 `review/` 为准。

只交一位 `gatekeeper`。`sentry_route` 桥与 `bell_gate` 钟共用同一套图；钟路多一次机关打断。`frames/<p1|p2>_<动作>/<段>_NN.png` 为无标记原尺寸 RGBA，朝左，256×224，32 PPU，Point。`timeline.json`、`anchors.csv` 以左上为原点，向下为正，包围框右下与鞋底 y 均为开边界；`origin=(128,212)` 是逻辑脚底，Unity pivot=(0.5,12/224)，近侧鞋原点对应 H7 的 y=180。镜像像素取 `255-x`，原点取边界 `256-x`。`front/rear` 是远近鞋的支点，不代表固定左右脚序；眼为盔内挂点，握点在盾背，tip 是盾尖。`shadow.png` 同画布同锚点单独叠底。角色不含投影、AOE、预警、受击闪光、场景位移。

| 片段 | 名义毫秒 | 使用条件 |
|---|---|---|
| idle / move | 800 / 800 | Approaching 静止/移动候选循环。走路按 96 px/s 横向设计，纵深或临停需视实际速度选帧。|
| gate_charge | 820 / 500 / 950 | 两阶段，竖盾。锁向后以 560 px/s 移动，最多 280 px。不会撞晕。|
| gate_slam | 520 / 130 / 880 | 两阶段，举盾砸地，520 ms 进入生效，首个攻击更新以自身锁定点结算一次。破势不可断。|
| gate_wall_charge | 720 / 500 / 720 | 仅二阶段，横盾。620 px/s，最多 310 px。表中恢复只供未撞墙时用。|
| wall_stun | 1400 | `WallStunned` 当刻终止冲刺和恢复，转入此段。|
| hurt | 320 | `FlashMs` 表现候选，无独立受击状态，不能覆盖正在播放的预警、攻击、换相、打断，不能暂停敌人。|
| break / bell | 900 / 1800 | 破势仅能中断两冲锋 Warning；`world.bell` 可断三招 Warning 或 Attacking，包含砸击。未破势不切。|
| phase | 900 | 存活、首次 HP≤120/240，`EnteredPhase` 优先于同帧打断，不叠加时长。折翼翻开，盾石开缝，伏身。|
| death | 600 | 熄眼倒地候选；规则直接 Dead，旧视图立即隐藏。独立视觉尾段需主会话决策。|

按 120 Hz 规则状态修正播放，`clip_ms` 整段、`segment_ms` 段内，`hold_ms` 持帧。进入 Warning 时直接读取 `CurrentAttack` / `ChargeDirection`，不等待 `EnemyWarning`（当前 `EnemyBrain` 未调用 onWarning）；进入 Recovering / Staggered 时招式已清空，需保留上一招及切换原因。关闭占位 1.25 倍缩放、旋转和旧影；旧文字距脚 75.2 px 会压住身躯，需外移。盾沿会伸出逻辑半径，战斗判定仍以规则为准。原速 GIF 45 ms 持帧按累计值取到 10 ms，邻帧最大差 5 ms；准确时序用表。

来源：`docs/美术并行排期与提示词-v1.md` E3，`.agents/art/swordsman/2026-12-25/H7/{scale.json,palette.csv}`，`Config/{Enemy,EnemyAttack,WorldRoute}.csv`，`Assets/Scripts/Combat/{EnemyBrain,BattleSimulation,CombatActor,CombatEvents}.cs` 和 `Adventure/CombatSliceView.cs`（2026-12-25 本地工作树）。提示与设计见 `DECISIONS.md`。本包原创可编辑像素绘制脚本：`source/guardian.py` 轮廓与调色，`poses.py` 关键姿势，`export.py` 出图和验证；按 pixelcore 分层思路用本机 Python 3.13.2 / Pillow 13.0.0，非模型生图或外部游戏素材。无外部像素、字体文件或另需授权素材；约 19 分钟，新增费用 0。E3 目录运行 `python -B source/export.py` 重建。`sha256.json` 为帧哈希。
