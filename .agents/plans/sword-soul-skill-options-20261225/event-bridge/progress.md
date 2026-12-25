# 旁路事件派发 · 隔离候选

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。依 [§9.4](../../../../docs/版本详细计划书-v1.md) 使用已盘点的 30 组主动和架势。**100 项旁路事件已在独立适配器回调，原版时间轴仍只处理 47 个 `hitbox`。** 未注册正式施放、生成实体、播放音画、修改时间轴或处理真实碰撞。

根目录运行（Python 3.10+、PowerShell 7.1+）：

```powershell
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/event-bridge/check.py
```

首次 `--write` 生成[逐技能报告](report.json)，无参重跑比对均返回 0。默认只写[本机回放](../../../tmp/sword-event-bridge/traces.json)。[检查脚本](check.py) 只读复用[时间轴组](../skill-timeline-probe/check.py)的 A/B/C 读取函数，以 [catalog.json](../catalog.json) 关联原规则、分段及[先前结果](../skill-timeline-probe/report.json)。[replay.ps1](replay.ps1) 将原战斗类、[适配器](EventBridge.cs)、[回放](Replay.cs)编译到内存；Python 独立按段时长、单精度归一时点与同刻最大顿帧核对结果。

## 接口与顺序

同一角色每技能一个 `CandidateReplay.EventBridge(config, sourceId)`，输入为经校验的只读规则，事件按段内 `index` 排列。`TryStart()` 成功才递增 `Cast`，使用 `Advance(deltaMs, resolveHit, dispatch)`；首段 `at=0` 在首次推进（可为 0）触发。`CancelCurrent()` 取消施放，`Reset()` 还清冷却，二者均不回退代号。`Delivery` 中 `SkillId` 使用 `swordsman_` 原 ID；在同一实例内以 `(Cast, SegmentIndex, Index)` 区分多段重复 `ref`，段序、事件序从 1 起。回调同步、只读，不在回调中切状态；实际投递副作用由下游负责，本验证不含异常恢复或跨进程幂等。

原 [SkillTimeline](../../../../Assets/Scripts/Combat/SkillTimeline.cs) 只公开判定边界回调。适配器将启用项投影到独立内存时间标记，复用原类的跨段推进、稳定排序、窗口和顿帧。时间标记仅借用 `hitbox` 回调通道，无几何或伤害，绝不导表。仅原始 `hitbox` 交 `resolveHit`，其返回值决定原顿帧；`lunge/projectile/sfx/vfx` 交 `dispatch`，不参加碰撞且返回假。`WallMs` 只给事件打时间标签，未给原时钟加步。若原类将来开放非判定事件，应直接用原接口并撤去此投影。

报告 `skills[ss_…].events[]` 的 `activeMs` 为无顿帧时点，`contactMs` 含前序全中顿帧。实际回调所在步末见轨迹 `observedMs`，不可替代逻辑时点。例如猛龙第二次突进和挥砍从空挥 290/410 ms 到全中 335/455 ms；大拔刀在 829 ms 依次派发远波请求、近身判定、特效、音效，近身命中不会把同刻音画推迟 45 ms。

## 实测范围与缺口

- 30 组 × 空挥/全回调命中 × 1 ms / 120 Hz / 单步跨完整施放，180 条完整回放，43,525 次逐步核对。每步与另一份未投影的原 `SkillTimeline` 比较当前段、经过时间、帧键、移动许可、冻结、冷却、有效时间和原始判定对象顺序。60 条生命周期回放覆盖重复零步、失败重启、取消（22 次处于顿帧）、取消窗/空闲重启、重置与重试；未重派或遗留尾部事件。另有独立合成样本核同刻双判取最长顿帧、段末接下段起点、停用事件、缩时，不计入上表。
- 13 个位移请求：B 六项保留 `ForwardPx`，C 两项保留 `DeltaXPx`，仅为段级参考；A 五项只有 `forward_44/38/34/40`、`back_30` 引用，`motionHint:null`，未从名字推断距离或速度。边界截短、曲线、纵深和追按分支均未执行。
- 2 个投射请求 `wave_runner`、`single_wave`：未接实体、轨迹、消亡和去重碰撞。C 组[几何演练](../batch-high/README.md)有远近分区约定，本回放不为远波追加判定。
- 45 音效、40 特效：仅按原 `ref` 派发，未核实播放资源、挂点、寿命、音量和命中反馈。试播层的实现另验。17 组无消耗钩子、13 组未绑定，资源与冷却仍无正式值，不用本报告决定选稿。

仅写本目录及 `.agents/tmp/sword-event-bridge/`，未开 Unity、改正式工程/原候选/档案/数值/游戏时钟或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；全局交接由主会话记录。
