# S1 / S2 × E1–E3 × F3 · 隔离战斗试摆 v01

**Unity Play Mode 试摆通过；可读性仍有返工项。** 先看 [同拍五招](check/warning.png)、[盔角为何看似命中](check/edge.png)、[双石脱手与遮挡](check/stones.png)、[双侧撞墙](check/walls.png)。48 张 [1194×672 原生相机图](native/)，7 张同拍旧占位与 20 张地面预警单层图在 [compare/](compare/)。均为 `Camera.Render` 直接读回，没有 IMGUI。检查拼图保留 1:1 或最近邻 ×2；盔角右上格专门将敌人提到前面并画标尺，其他格为截图裁切。

## 已实测与待处理

1. **脚底差 1 px。** [开场](native/01-spawn.png) 玩家脚点 (280,500)，旧 `Hero.prefab → IdleV2/hero_idle_0` 底中 pivot (64,0)，视图补 13 后屏幕底锚 y=513，靴底开边界 y=501；不能按剑尖 y=505 对鞋。[后左](native/10-back.png) (68,424) 与 [前右](native/11-front.png) (1126,582) 同样低 1 px，没出屏。[跳起](native/08-jump.png) 第 34 步规则高 47.99161，靴底 y=453，影子仍在 500；[落地](native/09-land.png) 第 68 步回 501，未重复升高。建议统一靴底定义后再决定旧偏移 13→12。仍用原斜侧待机，未用旧 315 ms 或 v05 动作稿。
2. **E1 视觉超前成立。** 同深度合成时玩家在前。[A 末段](native/04-horn-miss.png) `active_09` 腾空，敌中心 x≈310.33，盔角 x=261，朝左判定前沿 x≈286.33；画面多伸 49−24=25 px，玩家 x=280。此时本体有 1465/3887 像素被玩家盖住。[A 结束](native/06-missed.png) 中心 x≈306，仍差 2 px，HP 100。起冲中心从 566 改为 563，[B 结束](native/07-hit.png) 中心 x≈303，HP 76，玩家被推到 x246。建议收冲锋盔角或突出实际接触面，保留原判定。自然开局 [锁线](native/02-watch.png) 也明确显示 x280 不在路径内。
3. **E2 石头连续，同靶提示难分。** 第二房按原出生点直接开房，未模拟装备解锁。下方抛石偶 [441.67 ms](native/13-grip.png) → [450.00 ms](native/14-release-tick54.png) 撤拇指，石心都在 (723,487)；[458.33 ms](native/15-release-tick55.png) 到 (711,480)。文件名 tick54/55 指进入 Warning 后经过的步数，房间步数多 1。镜像 [右抛](native/27-mirror-release.png) 与 [离开靶心](native/28-mirror-air.png) 仍锁 (1090,500)。[首次触地](native/18-stone-land.png) 第 92 步中心 (280,490)、石底 y=500，Attacking 一毫秒；第 93 步 [落尘](native/19-dust.png) 一次伤害 22。另一只第 211/212 步分别触地 / 伤害，期间受伤冻结，不靠动画续伤。
   - [自然同靶](native/17-two-zones.png)：第 77 步，两只倒数进度 0 / 633.33 ms，图形覆盖相同 8480 像素；前排裂盾还覆盖后排本体 35 像素。建议同靶只留一条外框，按最早落地读倒数，另加双次刻线；盾标按其他敌人包围框避让。不要移动判定或锁点。
   - [压力站位](native/22-overlap-grip.png)：脚点各轴差 20 px 时，后排本体与上层总重叠 2242/3605（含自身手石），仅前后本体相交 1867；两枚盾标相交 184/1148。[同帧触地](native/24-overlap-contact.png) 两石 355/355 像素完全重合，下一步两个 `AttackResolved` 但仅一个 `PlayerHurt`。不可把叠图次数当伤害次数。
4. **E3 逼墙无裁切，撞晕须跟事件。** 实走桥路 [哨塔](native/29-gate.png) 和钟路 [旧门](native/30-gate.png) 均进入同一守门人。左样本预设 HP121 与近身位置，真实普攻第 30 步触发 [换相](native/32-phase.png)，右样本预设二阶段。冲墙中心 354→106 和 840→1088；预警删 62 px 中段，保留端帽，范围左 [68,392)、右 [802,1126)，深度 [457,543)。左右各移 248 px，`EnemyAttack→WallStunned` 分别为 49/48 个固定步，约差 8.33 ms；不要按估算 400 ms 提前切图。首帧盾缘距屏幕两侧均 3 px，侧墙必须在角色后。两次均 168 步后脱晕（1400 ms）。
5. **砸击只在构造样本验证。** `AttackSequence` 当前初始化为 0，未见递增。试摆单独给 1 和 x392，原 AI 选 [整盾砸击](native/31-slam.png)，玩家距 112 超出半轴 87，结算无伤。重置同一条件，真实 `Session.UseBell` 首次成功、第二次失败，发 `Interrupted/world.bell`，切 S2 已用态、[两处声波](native/39-bell.png)，[650 ms 后](native/40-bell-stun.png) 波纹撤掉，216 步脱晕。需由主会话决定选招轮次。预警采样读 `IsWarning/CurrentAttack`，本次事件流没有 `EnemyWarning`。

## 证据、复验和范围

- [导入表](imports.tsv) 440/440 项为 32 PPU、Single、Point、Clamp、无压缩和 Mip，NPOT None，sRGB、FromInput、透明色扩边；F3 图集分格后逐格导入，未测运行图集打包。坐标左上原点、右下开边。E1/E2 脚锚 (64,116)，E3 (128,212)，三者 Unity 底部像素 pivot y=12；S1/S2 中心 (597,336)。飞石中心 (14,14)，钟身 (597,202)。按 [图层位置](layers.tsv) 的 uid 回查导入表，再对照 [规则快照](snapshots.tsv)、[事件](events.tsv)、[脚底](feet.tsv)。
- [地标](zones.tsv)：20 帧单独渲染地标与背景做差（任一通道 >2），逐像素比较取整锚点后的规则范围、源 Alpha，二者差异均 0。仅验证图形覆盖，非逐位置伤害测试。直线是扫掠并集；投石矩形 ±53/40，砸击椭圆半轴 87/47。本次投石靶接近边界时会画出可走区，单列为表现决策。
- [遮挡](visibility.tsv) 与 [跨对象相交](crossings.tsv)：源 Alpha>0 按截图层序计算交叠，半透明相交也计入，未计旧主角影子；所有取样帧本体、地标和特效无屏外裁切。上层无重叠的全不透明像素对照原色，除 4 张玩家受击闪红外 702768 像素最大通道误差 ≤2。[指纹](evidence.json) 记录来源与抓图。Unity 启动阶段出现两次原生 `SUCCEEDED(hr)` 断言；探针运行无错误，`SCENE_CHECK_PASS`，退出码 0。
- `docs/美术并行排期与提示词-v1.md` 汇合任务；只读相邻 E1/E2/E3、F3、S1/S2 v01 原创稿和项目角色，未复制外部美术；系统字体只用于检查图。参考地图 `production-a/unity-trial` 的隐藏批处理与独立存档。北京时间 2026-12-25 约 20 分钟，新增费用 0。
- 仅复制所需文件。`DuskTown` Play Mode 真实 `OpenRoute`，临时档用首通奖励准备修复条件，独立重置后试另一支。固定步直接 `BattleSimulation.Tick`，`CombatSliceView.Draw` 保留主角与影子；副本探针换背景、隐藏占位敌人与旧标签，以 1:1 精灵按脚点 y 排序，按状态表抽取样片。接近段用静止姿势标尺。非连续录屏，未验正式绑定、HUD、手感、完整过房/救援存档、动态走路或主角新帧。退出钟路回镇已检查。

在根目录按顺序运行，Python + Pillow、已有 Unity 2022.3.62f3。独立副本和私有测试档在 `.agents/tmp/scene-trial/`。复验会刷新证据，勿同时打开该副本。

```powershell
python -B .agents/art/production-v1/scene-trial/run.py
python -B .agents/art/production-v1/scene-trial/check.py
```
