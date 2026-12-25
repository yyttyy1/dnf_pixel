# 位移与投射 · 隔离几何样机

2026-12-25 上海，`D:/dnf`。依据[版本计划 §9.4](../../../../docs/版本详细计划书-v1.md)完成 [12 组独立演练](index.html) 与[逐事件记录](report.json)。双击页面即可预览，可镜像、拖动、按事件定位、调整墙与点靶，选择中断并重试。所有几何均为原创建模，只观察接触。未选稿、接入、计伤、触发命中回调或改变正式时钟。

## 复验

工程根运行（Python 3.10+、PowerShell 7.1+、Node；浏览器检查另需 Playwright 和 Edge）：

```powershell
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/spatial-preview/check.py --browser
```

去掉 `--browser` 可只验数据与回放。首次 `--write` 生成本包 [samples.js](samples.js)、[report.json](report.json)，日常复验只读对照。原始逐次几何[轨迹](../../../tmp/sword-spatial-preview/traces.json)及 Edge [桌面](../../../tmp/sword-spatial-preview/wave-970.png)、[窄屏](../../../tmp/sword-spatial-preview/wave-340.png)截图仅写入 `.agents/tmp/sword-spatial-preview/`。

[检查器](check.py)读取 [catalog](../catalog.json)、A/B/C 规则和分段，调用既有 [replay.ps1](../event-bridge/replay.ps1) 在内存重跑 [EventBridge](../event-bridge/EventBridge.cs)，以原校验器和[桥接报告](../event-bridge/report.json)逐项核对 30 组 × 空挥/全中 × 3 种步长，再从实际投递取 `activeMs`。样机按主动时间播放，不模拟顿帧或改变引擎；浏览器播放速度不参与原时间轴。47 个 `hitbox` 中 **16 个属于这 12 组**，只读取原形状与时点，不增加新判定。13 个 `lunge` 和 2 个 `projectile` 是旁路请求，投射触点不加入 47 框，音画不消费。

## 依据与未绑定项

- [A 组](../batch-common/README.md)未提供结构化距离。只按既有方向，另从[外部夹具](fixtures.json)取三段斩 +28/+32/+36、后跳斩 −24、崩山击 +48 px；与图示不同，刻意不从 `ref` 解析数字。地裂·波动剑按规则独立前进、遇墙停止、每目标一次、无本体判定；起点 0、速度 0.375 px/ms、寿命 520 ms、范围 `(0,195]` 均为外部夹具，脱手后继续也按测试假设。
- [B 表](../batch-flow-mid/timelines.csv)六段取 `ForwardPx`，[C 表](../batch-high/motions.csv)两段取 `DeltaXPx`。只按段表移动，[动作展示](../motion-runtime/motion.json)不带动坐标。B 表合计/演示末脚点（px）：刺 24/53、跃 54/90、升 12/28、破军升龙击 76/72、猛龙 160/156。C 组末点相同不代表逐帧完全对齐。差异详见 `unbound.visualFootDifferences`。
- 大拔刀依据 [C 样机](../batch-high/replay.js)：829 ms 同刻发波和近身采样，近身 `[0,88]`，远波 `(88,268]`，0.5 px/ms、360 ms。同刻及之前中断不发波，之后中断只取消本体；210 px 处在 1073 ms 接触，最远端在 1189 ms 接触后销毁。原样机未规定波与墙，另以遇墙截短、墙上可接触、墙外不可达演练。
- [几何代码](space.js)以起始脚点为 0，朝向固定；后跳向后限位，仍朝前判定。自投递至本段结束做线性位移，撞墙后按实位取框。静止点靶高度 `−24`、纵深 `±18`、左右墙、点状波前为演练条件。每实例只负责一组，按施放代号、段号、事件号、目标号去重；大拔刀两区共用目标账本，多段斩保留各自事件。重试清空脚点、实体、已投递和目标记录，拒收旧代号。未绑定正式曲线、实体、障碍、动态碰撞体、空中/着地/免疫、漏按分支和实际战果。

## 实测

[几何复验](verify.cjs)通过 48 组镜像对照（320/38/9/0 px 行程限位），288 次步长对照（1 ms、1000/120 ms、137 ms 与单步），45 组中断和 45 组重试场景，40 次波边界用例，1,350 组与原 C 样机共同域内的接触数、时点及末位比对。覆盖重复投递、重叠的不同目标、同目标重复枚举、近身后移到远区、越过多个点、到寿命末点和贴墙。首次测试发现 66 px 点靶只能被三段斩前两次覆盖，按原宽度和夹具坐标补验 90 px 命中后两次，未改规则。

[浏览器复验](browser.cjs)离线 Edge 970/340 px，逐组打开、检查无横溢、定位、拖动、镜像、墙外、重试与播放暂停，零页面错误。上述结果仅覆盖本包。未改旧预览、原包、正式工程、玩家档、数值或时钟，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；全局交接由主会话维护。
