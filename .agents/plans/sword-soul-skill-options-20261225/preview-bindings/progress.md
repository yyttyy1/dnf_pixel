# 剑技隔离预览 · 资源引用实测

2026-12-25 上海 · [计划 §9.4](../../../../docs/版本详细计划书-v1.md) · **原版独立引用未闭合。** 30 组的动作与音画确实能渲染；85 个音画事件中有 60 个依赖同刻判定框，另 15 个只按关键词识别。本包的严格入口能拦截错名及漏项，未改写或接入[统一页](../sword-soul-skill-preview/index.html)。本次 PASS 只表示实测与这份清单一致，包含已知的回退行为。

[逐段与逐事件清单](bindings.json) · [严格入口](bind.js) · [复验脚本](check.cjs) · [浏览器采样](observe.cjs) · [本机逐次证据](../../../tmp/sword-preview-bindings/evidence.json)

## 复验

项目根目录，用 Node、Playwright、Edge 运行：

```powershell
node .agents/plans/sword-soul-skill-options-20261225/preview-bindings/check.cjs
```

已用 `--write` 首次生成清单，再无参复验通过。无参仅写 `.agents/tmp/sword-preview-bindings/evidence.json`；发现源指纹或行为变化会失败。更新基线前须复核变更及分类，再显式加 `--write`。清单使用 UTF-8、LF 归一后的 SHA256，校验[桥接报告](../event-bridge/report.json)、[动作表](../motion-runtime/motion.json)、[动作播放器](../motion-runtime/runtime.js)、[音画层](../fx-runtime/fx.js)、[统一数据](../sword-soul-skill-preview/candidates.json)、统一页与本包入口。比对内联播放器和载入数据，未执行或改写上游生成器。

离线 Edge 159.0.4402.78，零页面错误、零额外请求。30 条轨迹、114 段、147 个事件对齐；22 项支援和 3 项排除未作动作绑定。452 个关键帧连同换段持帧共 456 个采样点，逐个核 `getState()`、实际 `drawImage` 裁片与目标位置、手和剑尖，87 个使用中的图集单元均有透明及有效像素。114 个 `anim` 各自换错时严格入口拒绝；原播放器在每组所有 `anim` 都换错时，逐段起点仍与正常画面一致，实际按 `tracks[id]` 和时间取图。

| 原版路由 | SFX（45 次，30 种 ref） | VFX（40 次，37 种 ref） | 实测依据 |
| --- | ---: | ---: | --- |
| `exact` | 1 | 8 | `steel_ready`；`dusk_crescent`、`field_boundary`、`cross_joint`、`silver_arc`、`rain_marks`、`converge`、`echo`、`cross_mark`。单独有效；错名、删除会改变输出。 |
| `exact-on-hit` | 0 | 1 | `grip_release` 预览 292 ms，309 ms 采样：空挥 0 差异像素，注入既往 `Hit` 后 489 个。统一页不提供这个结果。 |
| `keyword` | 15 | 0 | 原版识别 `windup` / `prepare`，改成不存在的 `__missing_windup__` 仍逐样本同音。 |
| `shared-hitbox` | 29 | 31 | 保留原事件单独测试时无声或无像素；错名或删除它，整组原输出不变；去掉同刻整组才消失或变化。 |

使用实际页面的 `SwordPreview.mount` 与 `SwordFX.create`。对每条音画在独立实例里按预览时间喂帧：声音跨过前 1 ms 到目标点，重复同点不得重发。检查已连到 `destination` 的真实 `AudioBufferSourceNode.start()`、非零 PCM、时长与销毁，浏览器输出静音。视觉在事件后 17 ms 比较透明层像素（差异 460–12,148）；独立笔刷另测前 1 ms 和寿命结束。每条均做错名、删除、仅留本条、移除整组对照，非正式战斗回放或听感验收。没有把 `hitbox` 当作实际命中。

## 复用与合并位置

- `[技能 ID].events[]` 用 `segmentIndex:index` 唯一定位，不以同名 `ref` 去重。`activeMs` 是桥接有效时间，`contactMs` 含前序全中顿帧，`previewMs` 按原页面取整且不加顿帧。85 条中有 28 条两种桥接时间不同，6 条有非整数毫秒取整。`cue` 列出同刻所有伙伴；`ordinal` 是该组挥动序号，从 0 起。`spanMs` 为笔刷上限或原始缓冲时长，动作音会被下一声截断。
- 29 处挥动三项合并（其中大拔刀 829 ms 还带 `single_wave`），同一 `hitbox` 同时替代 29 音和 29 效。另有银光落刃 `impact_ring` 在 290 ms 走 `ripple`、崩山击 `stone_dust` 在 303 ms 走 `fault`，也靠判定框。小拔刀 249 ms 走 `horizon`，幻影剑舞六次 `shuttle` 各有事件序；破军升龙击 0 ms 的前摇音与位移同刻，原版仅选一次动作音。不能用整组有声有图反推每个 ref 可寻址。
- 未声明两类事件的 7 组：上挑、连突刺、空中连斩、裂波斩、三段斩、地裂·波动剑、后跳斩。另缺显式 SFX 的 7 组：鬼斩、银光落刃、刀魂之卡赞、崩山击、十字刃、月光斩、嗜魂之手。另缺显式 VFX 的 2 组：格挡、流心起式。这些是缺钩子，不计入 85 条；原版可从其他事件补提示。
- 故障复验：未知动作轨直接抛错，损坏内嵌 PNG 的隔离副本 `ready` 拒绝为 `EncodingError`。未知 FX ID 原版空绘、`unlock()` 为假，缺 FX 层原版禁用两个按钮，模拟设备失败静默。严格入口拒绝未知 ID、缺任一渲染器、114 个错别名、85 个错 ref 和 85 次漏项，均在调用前拦截。

## 给后续修订组的接口

按 `fx.js` → `runtime.js` → `bind.js` 顺序内联；`manifest` 传本包 `bindings.json` 的已解析对象，`skill` 取统一数据的一条带 `phases` 的原项。页面不需联网或修改游戏时钟。

```js
const checked = window.SwordBindings(manifest);
const player = checked.mount(stage, {id: skill.id, skill});
await player.ready;
// 使用原来的 seek / play / pause / getState；换项前 player.destroy()。
```

`checked.resolve(options)` 校验后返回副本；`checked.create(options)` 供单独测 `fx.draw(ctx,frame)`、`unlock()`、`destroy()`，不要与播放器内建音画重复投递。校验入口只认已登记别名和原始事件序列，不能让原渲染器新增独立资源。修订时先按 `(id, segmentIndex, index, type, ref)` 解析到明确的共享或独立笔刷、锚点及合成音，再决定合并播放；保留无钩子的通用提示并显式标记。把命中结果接给条件笔刷，继续检验错名与单项缺失，修订后重新采样。未改正式工程、旧包、数值、时钟或档案，未选稿或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；公共交接由主会话维护。
