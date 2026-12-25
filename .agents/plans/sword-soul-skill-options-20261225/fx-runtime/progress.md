# 非觉醒候选 · 特效与短音效回放层

2026-12-25 · [fx.js](fx.js) 已交动作组与统一预览组。**隔离候选，未选稿、未进正式工程。**

- 消费 [统一清单](../sword-soul-skill-preview/candidates.json) 里有分段的 30 组、147 条事件；忽略 22 项被动和三个排除项。角色与动作由其他包提供，不烘入光效。尺寸 640×360，y ≥ 308 留给控件。
- 参考项目 [事件定义](../sword-soul-skill-vfx-audio/README.md) 与 pixelfx 本地规范。只参考 `melee/sword-slash`、`melee/double-slash` 的短促爆发与亮芯节奏。新写 Canvas 像素笔刷、30 套轨迹映射、噪声与衰减振荡短音，未引入外部图、示例人物、音频样本或音乐。原始源码留本包，可离线内联。
- 三轮 [Edge 关键帧检查](../../../tmp/sword-fx-runtime/contact.png)：先看轮廓，再分层纠正暗边吃白芯，最后区分崩山击的双环碎石、破军斩龙击的合刃和流星落的斜向落点。对照图只有技术效果层，不是待选稿或正式动作图。小拔刀在 249 ms 横扫；大拔刀在 829 ms 出刀后有独立推进的弧波。未决定小拔刀 A/B。

## 接口

先内联 `fx.js`，后内联 `motion-runtime/runtime.js`。`window.SwordFX.create({id,skill})` 返回 `{draw(ctx,frame),unlock(),destroy()}`。`id` 与 `skill.id` 对应，`phases` 和 `events` 必须来自同一清单。没有独立计时器；调用方负责每帧清场和镜像，先画角色再叠加特效。

- `frame` 提供 `ms,prevMs,x,y,handX,handY,tipX,tipY,targetX,targetY,playing,sound,muted,seek,cycle,effects`，坐标为逻辑像素，`x,y` 是当前角色脚点。重播时递增 `cycle`，拖动时 `seek=true`。`effects=false` 可单关视觉。取消/失败可传 `cancelled` / `failed`。
- 默认无音频上下文；在打开声音的用户手势内调用 `unlock()`，成功再置 `sound=true` 并重播。暂停、拖动、倒退、消音、收招和销毁清理发声节点。每个实例独立；结束务必 `destroy()` 关闭音频上下文。设备故障回退静默。
- 以段起点与段内 `at` 换算毫秒。相同毫秒的 `vfx/sfx/hitbox` 合并；仅有判定框的动作以挥动提示补全。**判定框不等于命中**。默认没有碰撞结果，不假播接触、破招或抓取成功。可选 `frame.results=[{ms,type}]` 为本轮绝对时间结果列表：`Hit`、`Blocked`、`PerfectBlocked`、`BreakFailed`、`Interrupted`（破招成功）、`PlayerHurt`；`SkillCancelled`、`SkillFailed`、`PlayerInterrupted` 静默清理。同刻阻挡和失败覆盖命中；一次最多保留一个结果音与一个动作音。预览不含战斗预警总线或音乐混音。

## 复验

在根目录执行 `node .agents/plans/sword-soul-skill-options-20261225/fx-runtime/verify.cjs`；`--sheet` 只生成无角色对照图。需要本机 Playwright 和 Edge。[验证脚本](verify.cjs) · [本机报告](../../../tmp/sword-fx-runtime/verification.json)。

- 实测 30/30 组，步长 12 ms 共 1,565 帧，浏览器主线程绘制调用均值约 0.133 ms（不含屏幕合成）。30 份关键帧和首个音频缓冲能量各自有别，采样峰值 0.183 以下；单个缓冲首尾为零。
- 每组验证静音、禁用特效、拖动与暂停、重复采样、末帧清空、6 类模拟结果、3 种终止及销毁。另验双实例独立静音、重播、无设备，以及真实点击创建和关闭 Web Audio 上下文。批量音频用浏览器 AudioBuffer、模拟播放节点采样；浏览器输出静音。未验证真实碰撞、统一页最终接线、音频设备听感、Unity 或真人操作。
- 写入仅限本包与 `.agents/tmp/sword-fx-runtime/`。未改正式工程、配置、原包、数值、时钟或档案，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接由主协调会话统一记录。
