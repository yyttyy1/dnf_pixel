# M4 战斗预警显示候选

2026-12-25 13:49 上海。已核对 S2、F3、五招、EnemyBrain、BattleSimulation 和 CombatSliceView。旧线宽 6.08 px，无墙裁切和半径；旧砸击半轴 75×37，实判 87×47；飞石实判矩形。只在本目录制作单个预警渲染器的差分和隔离验证。锁向、落点、进度和显隐从快照读取，事件和音效由原入口负责。已确认原版不能自然轮到砸击，分开报告构造与叠选招候选结果。

14:04 上海，完成待接入。主会话入口：[原寸叠图](comparison.png)、[单文件差分](warning-view.patch)、[候选源码](edit/Assets/Scripts/Adventure/CombatSliceView.cs)、[原规则实测](base/result.txt)、[叠选招实测](turns/result.txt)。基于 master `ffbfc53`，只读使用 S1/S2 背景和 F3 范围说明。`git apply --check --whitespace=error` 通过，未应用到工程、未提交，未读写玩家档。

## 显示层

- 每个敌人一个 SpriteRenderer，替换旧的 Area、Line。`IsAlive && IsWarning && CurrentAttack != null` 才显示。`WarningProgress` 只调着色，形状和锁点不变则复用遮罩；方向箭头、内描边、填充共一张纹理，换形时和 Dispose 时释放。未监听、消费或补发事件，保留各入口已有的 `EnemyWarning → WarningCue`。若以后接 F3，应替换当前标记，不并画。
- 冲锋按 `ChargeDirection` 和 `ChargeAxisY` 计算 `speed × activeMs`，敌中心夹到 `[Left + Radius, Right − Radius]`，两端补半径，深度半轴 `rangeDepth/2 + 12`。这是扫掠并集。飞石锁 `TargetX/Y` 矩形，砸击锁 `TargetX/Y` 椭圆。所有图形按脚底可达区 X 68–1126、Y 424–582 直裁，贴墙椭圆保持中心和半轴。只作几何显示候选；没有导入美术、修改战斗、调整 HUD 或改音频。

| 中场 | 原版 | 候选 / 实际（像素） | 原版漏报面积（像素中心） |
| --- | --- | --- | ---: |
| 巡山冲撞 | 260 × 6.08 | 308 × 76 | 21848 |
| 飞石 | 86 × 64 椭圆 | 106 × 80 矩形 | 4148 |
| 守门冲撞 | 280 × 6.08 | 356 × 82 | 27512 |
| 砸击 | 150 × 74 椭圆 | 174 × 94 椭圆 | 4136 |
| 撞墙冲锋 | 310 × 6.08 | 386 × 86 | 31336 |

## 实际验证与边界

本机 Unity 2022.3.62f3，隔离工程 **Editor Play Mode / Direct3D11**。原版只在临时副本改类名以并排载入，候选用真实 CombatSliceView。Camera.Render 只渲染预警层，1194×672 原寸取回 Alpha；[对照图](comparison.png) 是取回的旧新缓冲区再与 S1/S2 合成，非完整场景截图。原图在 `base/`，为预乘 Alpha。未测正常入口、人物遮挡、非整数缩放、听感或真人体验；队列计数不能代表实际扬声器播放。

1. 五招 × L/R × 480/51/0（三档为目标距同侧墙的像素，0 同时在左上或右下角）。指定位置、阶段和选招序号，真实 Tick 触发预警；推进 EnemyBrain 至出招结束，取冲锋真实首尾，在独立对象上用 `ResolveCharge` 或 `ResolveArea` 逐点核对可达脚底，按像素中心取样，不是数学连续域证明。两套脚本各 30/30 例漏报、越界均为 0。撞墙中心 106/1088，近墙 51 时左右均为 127×86，原线各越墙 408 像素；近墙及角落均撞晕，中场未撞晕。
2. 两只抛石偶同时预警各画一次，移动后落点不动；暂停反复 Draw 复用同一张图。穿过首领锁线不改方向。生效首帧、破势、不可破砸击被敲铃、半血转阶段、死亡、重试及换房缩减敌数均撤标。原版自然回放第 519 tick 为守门冲撞，预警队列 0；另叠 `enemy-turns/edit` 后同帧自然出现砸击，依次只有 `gate_charge,gate_slam` 两个预警事件。

根目录复验（Python、Pillow、本机 Unity、微软雅黑）：

```powershell
git apply --check --whitespace=error .agents/plans/m4/warning-view/warning-view.patch
python -B .agents/plans/m4/warning-view/verify.py
python -B .agents/plans/m4/warning-view/verify.py --turns
python -B .agents/plans/m4/warning-view/compare.py
```

`verify.py` 在本目录新建并回收隔离工程，只复制必要脚本和 `CombatConfig.json`。本轮 token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主会话统一维护。
