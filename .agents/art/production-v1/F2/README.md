# F2 · 铃庭战斗接触反馈 v01

2026-12-25，上海。**原创像素候选，待主会话和用户审阅；未接 Unity。** 按 `docs/美术并行排期与提示词-v1.md` F2：依真实事件分工，结果一眼可分，透明独立播放，不改结算、不占角色分件。冷银斜芒击中，暖橙三楔受击；普通挡蓝弧，精准挡金菱；霸体完整、打断撕开；撞晕绕星、消亡散屑、转阶段升拱；起跳向上卷、落地向两侧铺。

先看 [明暗、山道和钟楼、灰度、邻帧对照](review/compare.png)，再看 [原速](review/normal.gif)、[四倍慢放](review/slow.gif) 和 [逐帧表](review/sequence.png)。叠图青为前、白为中、红为后，中间帧取所列序号且至少 F01。GIF 分行重播，行间停顿只为审阅；透明原速和慢放分别在 `review/normal/`、`review/slow/`，APNG 末加清空帧，播一次。游戏候选只有 `render/<id>/*.png`；[清单](render/index.json) 给出文件顺序、每帧毫秒、总长、锚点与偏移。97 张 128×128，32 PPU，建议 Point、无压缩、直通透明。`origin` 从画布左上起算，Unity 归一化轴心为 `(x/128, 1-y/128)`；`offset` 为从地面基点到特效轴心的屏幕像素候选，右正下正。不可当作判定框。

## 交接约束

[职责表](event-map.csv) 与 `Assets/Scripts/Combat/CombatEvents.cs` 顺序一致。按 `BattleSimulation.cs`、`CombatActor.cs`、`EnemyBrain.cs` 和 `Assets/Scripts/Adventure/CombatSliceView.cs` 核对。后续从 `CombatSliceGame`、`M2AdventureGame`、`M3TownGame` 现有消费口分发，不能再排空队列。只依据已结算事件触发；`play_ms` 是一次性素材自身节奏，不能代替技能、顿帧、硬直、无敌或跳跃时钟。暂停冻结；事件点锁定，不追下一帧朝向；切房、重试和退出清除实例。

- `Hit` 是整次判定的合并信号。缺受击点时沿事件时朝向读取 `Config/SkillEvent.csv` 对应技能 OffsetX，普攻 40、追斩 44、破势 42；配 H7 参考刃高 -45。仅作近似，真实连接点优先。`BreakFailed` 同样无目标坐标，空挥不播。背后或收招未挡只看 `PlayerHurt`。受击三楔朝击退方向；缺方向须参考施击者相对位置。空中受击加当时高度，不重复击退。
- 破势成功可能依次有 `EnteredPhase`、`Interrupted`、合并 `Hit`，击杀则为 `EnemyDied`、`Hit`；按来源及目标定位，不还原攻击判定。转阶段沿两侧、打断居中，重合时短命中可降亮。钟铃由 F3 播波纹，F2 只在目标播裂锁。死亡残屑独立于敌方渲染器。
- 起落尘不新增枚举。只对同一战斗实例和房间中连续的 `IsJumping` 上升、下降沿各播一次，落点用当时脚下地面。`ClearPendingInput`、暂停、换房、重置使观测失效时重新采基线；不要把清空跳跃当作落地。

## 来源与复验

只读 `.agents/art/swordsman/2026-12-25/H7/{scale.json,palette.csv}`（315 ms 未定稿投影，取足底、胸、护手和色阶）。H7 并非格挡动作；招式与敌人挂点均为待核候选，需 H6/H9/H10、E1–E3 和 F1 最终帧复核；用现有 `Assets/Art/World/DuskTown/battle_{mountain,tower}.png` 局部做检查，S1/S2 换图后还需复核。仅检查图用系统微软雅黑，不附字体。图案、时序和脚本为本包原创，项目内使用；只调用项目内 pixelfx 绘制内核与导出工具（MIT，见 `.agents/skills/pixelfx/SOURCE.txt`），未移植示例配方。约 20 分钟，无安装、外部生成或新增费用。

从本包目录依次运行（Node 24.16，Python 3.13、Pillow 13）：

```powershell
node source/export.mjs
python source/review.py
node source/check.mjs
```

`source/contact.mjs` 中可改每款造型和节奏。首轮修复消亡空尾帧，次轮重画起落尘，末轮校正对照取景并优化弧线和多边形填色。`review.py` 逐帧解码 APNG 对比像素及时间。[离线验证](review/check.json) 在包内按 pixelfx 约束取样，不往技能目录写入。看过序列表、消亡和尘团局部、明暗场景对照；动态回放按帧解码验证，未在引擎内验收音画、旋转、遮挡、顿帧或完整实机手感。
