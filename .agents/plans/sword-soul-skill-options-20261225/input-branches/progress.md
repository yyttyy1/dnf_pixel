# 剑技语义输入与分支回放 · 2026-12-25 上海

按[版本计划 §9.4](../../../../docs/版本详细计划书-v1.md)及[送选前缺口](../sword-soul-skill-preview/gate.md)完成 **30 组、719 条隔离脚本**。逐组比对成功路径的 147 次回调、47 个本体判定及全中时长。12 组可在原末段窗口取消；18 组零窗口仅演练强制停止、受击和禁用。[机器表](report.json)按 `skills[ss_…]` 查询 `number`、`input`、`start`、`release`、`hitMs`、`cases`、`notApplicable`，其中 `inputsSHA256` 记录复验输入，不代表同版汇合已完成。

工程根目录，Python 3.10+、PowerShell 7.1+：

```powershell
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/input-branches/check.py
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/input-branches/check.py --show B03:stance-recovery
```

[检查器](check.py)调用[消耗组读取函数](../cost-adapter/check.py)，按 `ss_` / `swordsman_` 对齐[预览编号](../sword-soul-skill-preview/candidates.json)与分段、[计时](../skill-timeline-probe/report.json)、[事件桥](../event-bridge/report.json)、[费用](../cost-adapter/report.json)。[内存编译入口](replay.ps1)跑[语义脚本](scenarios.py)和[隔离角色](InputBranches.cs)，复用原 `CostAdapter → EventBridge → SkillTimeline`。运行前后比较定义和指令未变。无参复跑对照机器表，只重写[本机轨迹](../../../tmp/sword-input-branches/traces.json)；`--show 编号:用例` 额外打印该条输入、断言和实际轨迹。仅 `--write` 在测试通过后刷新机器表。

| 单例 | 已核对的分支 |
| --- | --- |
| `A03:front-left`、`A03:back`、`A03:let-go` | 两种朝向仅 `[60,400)` 主动毫秒内持守挡正面；59、400、松开、暂停失去按住或背击都走受击，绝无精挡或回蓝。 |
| `A07:membership`、`A07:replace`、`A07:field-retry` | 208 ms 落印产生本轮令牌。重复进入不叠层，退出、替换、外部超时、禁用、重试清除；前一轮过期回调不能移除新领域。 |
| `A08:immune`、`A15:qualification`、`A15:lost-grab` | 空挥、免疫、被挡转收招；成功才可旋转或喷发；A15 跨职许可默认无，控制后受击不能补发。 |
| `A02:resist`、`A04:dedup`、`A13:dedup` | 抗浮空仍有接触；前冲才可连突刺。同一技能、施放轮次、段号、事件序、目标只结算一次；11 个多判定动作均测重复样本、第二目标及首击后中断。 |
| `A05:no-land`、`A06:land-between`、`A09:resist`、`A12:turn-after-start` | 空中下压与地面起跃均须判定前收到触地信号；无触地、过早、过晚、提前中断均无冲击。空斩落地清追按。抗击退保留命中。后跳门槛及反切方向锁定。 |
| `A10:skip-2`、`A10:skip-3`、`A14:clear-buffer`、`B01:restart` | 每次追按只授权下一段，不补发跳过的位移、判定和声画；漏按走原末段等长收招。B01 独立普攻连段重入从首刀开始。 |
| `B02:derive-B04`、`B03:stance-recovery`、`B06:stance-cooldown` | B02 的 `stance` 段 `[90,310)` 可转刺、跃、升；89、310、直接派生、重试或起式禁用均拒绝。派生费用或装配失败保留本次架势，成功仅消费一次。 |
| `A11:wrong-wave`、`C04:remote`、`B07:release`、`C07:qualification` | 先有请求才接收独立波回执，核技能与施放号；发波前中断、重试旧回执失效。B07 249 ms、C04 829 ms 分列；C07 默认不满足 90 级范围，需显式跨版本演练。 |

`press` 是语义动作；`move`、`land`、`incoming`、`target` 等由外部夹具给出。`at` 等待本次主动毫秒，`wait` 用 1 ms 测试步长，推进量来自原适配器，顿帧不会提前消费追按窗口。`follow` 只在紧邻前段接受一个新输入，窗口见 `start.follow`（左闭右开）。漏按或抓取失败时结束完整路径，保留末段收招忙碌时间。B01 采用独立连段、B02 采用共用架势属于演练约定，不决定正式槽位。B01/B02 显式注入双零，其他动作临时借计时对照 25 MP / 8 秒；每组另测缺绑定拒绝。**正式成本和冷却仍全部未绑定。**

各组均测释放、错误状态与语义、未装配、受击、终止、禁用、切招、暂停、重试。26 组本体攻击及 A11 独立波回执各测空挥、普通挡、精挡、外部破招成功和失败，共 135 条。`breakProbe` 仅演练收到破招许可时的结果，默认攻击不获破势能力。A03、A07、B02 没有攻击判定；A11 没有本体判定。未计算伤害、真实位置碰撞、领域范围或时长、跳跃物理、投射寿命、音画和设备输入；仅模拟单个待回执波。实际空间和声画分别由[空间包](../spatial-preview/)与[引用包](../preview-bindings/)验证。D 组、旧四招与房间回归、统一页面同版联验和真人手感仍须在对应包或汇合阶段核验。

只写 `input-branches/` 和 `.agents/tmp/sword-input-branches/`，未改上游、正式工程、玩家档、数值或时钟，未开 Unity、送选或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由主会话维护。
