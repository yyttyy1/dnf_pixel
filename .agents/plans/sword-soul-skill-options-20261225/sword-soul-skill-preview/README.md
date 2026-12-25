# 剑技候选 · 内部对照册

双击 [index.html](index.html) 离线打开。按名称、别名、编号或 `ss_` ID 搜索，按类别浏览。用右上角选择第二招，两张卡片可同时重播或暂停，也可分别切换 1 / 0.5 / 0.25 倍速、镜像、逐帧、拖动进度、开关特效和声音。点击金色毫秒数定位到对应画面。浏览器默认静音；换招销毁两侧旧实例。仅在本页比较，不保存选择。

- 动作与架势 30 组：A 基础 15、B 剑术 8、C 高阶 7。状态与被动 D 共 22 条，仅显示前置、触发和限制。目录含跨职、跨等级与版本待核项，不代表均已开放。三个觉醒大招只列为排除项。
- 大小拔刀并排：搜索「小拔刀」，在右上选 C04「破空拔刀斩」，按「两招同时重播」。也可在本地文件地址末尾加 `?skill=ss_draw_slash&pair=ss_air_break_draw`。B07 接触 249 ms，C04 近身接触和飞行物释放均为 829 ms；实际命中仍要看碰撞。见[宽屏](../../../tmp/sword-soul-skill-preview/pair-1440.png)与[窄屏](../../../tmp/sword-soul-skill-preview/pair-390.png)。
- 金色时点为设计时刻，按招式的原始段长展示。全中顿帧合计和取消窗口引用[原时间轴计时报告](../skill-timeline-probe/progress.md)。页面不模拟命中顿帧、目标碰撞、资源扣除、架势派生或实战判定。B、C 表的 Role 是招式定位，不是已绑定按键。

## 复现

在 `D:/dnf` 执行，需 Python 3、Node 及本地 Playwright、Edge：

```powershell
python -B -X utf8 .agents/plans/sword-soul-skill-options-20261225/sword-soul-skill-preview/build.py
node .agents/plans/sword-soul-skill-options-20261225/sword-soul-skill-preview/verify.cjs
```

[build.py](build.py) 保留 [catalog.json](../catalog.json) 顺序，只取 `batch-common`、`batch-flow-mid`、`batch-high`、`batch-passive`，生成 [candidates.json](candidates.json)。组装 [template.html](template.html) 前按 30 个 ID 比对计时报告的来源、段序、总长、事件数和计时状态；缺文件或不匹配即失败。先内联 [fx.js](../fx-runtime/fx.js)，再内联 [runtime.js](../motion-runtime/runtime.js)，通过 `SwordPreview.mount(stage,{id,skill})` 连接。向[临时预览目录](../../../tmp/sword-soul-skill-preview/)输出同版页面和清单，另存依赖摘要。

[verify.cjs](verify.cjs) 在浏览器加载真实单文件，记录原播放器的生命周期、每组逐帧绘制与开声调用。验证前后核对输入与成品 SHA-256、两份页面和清单一致，成功后写入 [verification.json](verification.json)。回放帧数受浏览器调度影响。详情见[进度](progress.md)。
