Handed over at min 16 of 8 (201 %), OVER BUDGET. Open: 6 (view-drawn not ticked; side-parts not ticked; limb-split not ticked; marks-hold not ticked; whole-px not ticked; floor not ticked).

# E2 v01 · 抛石偶「采石狸」· 2026-12-25

**原创动作候选，待审，尚未导入 Unity。** 首行是 pixelcore 离线看图回执：8 分钟是自设看图预算，无付费。约 20 分钟制作及核验，全部在本包。Pixelcore 只用于角色规划、轮廓和对照图复核；原生 PNG 用本机 Python + Pillow 按原创逐像素轮廓、独立关节、手定姿势制作。未使用外部美术、原作贴图、字库文件或商用生成服务。许可记录：本工程原创，项目自用，共享色取项目 H7，不引入第三方资产。

提示：用高耸的双尖青瓷兽面、空心琥珀眼、短木节双足、铜铰大臂、赭色编篓区分低盔冲撞者；先摸背篓，托起金脉岩，腰肩带动过顶抛出，张手压低再回位。不绘预警圈或落尘。输入为项目 `docs/美术并行排期与提示词-v1.md` E2、`.agents/art/swordsman/2026-12-25/H7/{scale.json,palette.csv}`、`Config/{Enemy,EnemyAttack}.csv`、`Assets/Scripts/Combat/{EnemyBrain,CombatActor,BattleSimulation,CombatEvents}.cs`、`Assets/Scripts/Adventure/CombatSliceView.cs`，只读。H7 是比例参考，敌人不继承剑士握点。

先看 [原速](review/throw.gif)、[¼ 速](review/throw-slow.gif)、[关键姿势](review/throw-2x.png)、[正反与剪影](review/contrast.png)、[飞行与落点](review/flight.png)、[共用动作](review/motions.gif) 和 [共用慢放](review/motions-slow.gif)。`review/*-strip.png` 是原尺寸动作；`*-onion.png` 旧姿橙、新姿蓝、重合灰。时间精确版为 [原速 APNG](review/throw.png) 和 [¼ 速 APNG](review/throw-slow.png)：解码 1101/4404 ms，接触 1/4 ms。浏览器可能钳制极短帧，GIF 预览按 10 ms 量化，省略无法表达的单毫秒；不得从它提取规则时长。

## 组装与时钟

- [manifest.json](manifest.json) 记录素材 ID、相对路径、协议和 SHA-256；[timing.csv](timing.csv) 按各动作本地毫秒半开区间给 55 帧、近手掌心、石心、拇指层、脚接触。母版面左，左上原点、右下开区间、屏幕 y 向下。128²、32 PPU，地锚 (64,116)，Unity pivot (0.5,0.09375)，Facing > 0 时水平镜像，点 x→128−x。避免复用占位的 0.88 缩放、整体倾斜和固定高度标签。位移只取规则。
- 层序：`props/shadow.png`→`frames/` 本体→独立 `props/stone_00.png`→表中有 `thumb/` 时才加指层。背篓中的储石为服饰细节；本体没有投掷物、投影、预警或伤害反馈。石图 28² 中心 (14,14)，落地底边 (14,24)。
- `thrower_stone`：0 ms 取实例 `TargetX/Y`，90–450 ms 握石。420 ms 最后一握，450 ms 掌心 (33,50) 张开，石心 (27,43) 无跳变。飞行起点 `S=(X+37*Facing,Y−73)`，终点 `D=(TargetX,TargetY−10)`；`u=clamp((StateMs−450)/300,0,1)`，石心 `lerp(S,D,u)+(0,−280u(1−u))`，8 个角度 `floor(8u)%8`。每个敌人各自持有锁点，独立飞石只作展示，中断、死亡、换房立即撤回。不要用 `EnemyAttack` 事件携带的施放者坐标替代落点。`BeginWarning` 写状态和锁点，现版本未调用 `onWarning`，应从状态取值。
- `[0,750)` Warning 含飞行；`[750,751)` Attacking 石图 00 底缘触锁点；`[751,1101)` Recovering 清石。120 Hz 下切入 Attacking 后下一次 AdvanceAttack 只结算一次，实际按状态和 StateMs 对齐，禁由动画触发伤害。Range 86×64，ResolveArea 对玩家脚点实测代码条件是矩形 `|dx|≤53、|dy|≤40`。落尘和预警由 F3 另做。
- Approaching 无位移用 1200 ms 待机、有位移用 640 ms 原地步行（水平 78 px/s，每周期 49.92 px；退步反向取相位），纵深及变速滑步待实机。hurt 320 ms 是 FlashMs 表现候选，不能中断攻击；破势 Staggered 900 ms。死亡 480 ms 碎散仅候选，当前视图会直接隐藏死亡单位，不延迟结算。

在 E2 下运行 `python -B source/build.py` 后 `python -B source/check.py`。可编辑造型 `source/paint.py`、姿势 `source/poses.py`。已看原图、剪影、关节遮挡、邻帧与落点合成；[核验](review/check.json) 读取磁盘复验 72 张透明图、时长及 APNG 落地像素。未做实机、双怪遮挡、真人动作观感验收，pixelcore 自动勾选项目见首行。
