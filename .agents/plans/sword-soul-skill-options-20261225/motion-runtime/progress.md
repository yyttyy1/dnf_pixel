Handed over at min 14 of 10 (143 %), OVER BUDGET. Open: 6 (view-drawn not ticked; side-parts not ticked; limb-split not ticked; marks-hold not ticked; whole-px not ticked; floor not ticked).

# 30 组主动候选 · 隔离动作回放

[统一预览](../sword-soul-skill-preview/index.html) · [双刀联验副本](../../../tmp/sword-motion-runtime/index.html) · [同屏截图](../../../tmp/sword-motion-runtime/pair.png) · [姿态原倍](../../../tmp/sword-motion-runtime/poses.png) · [动作数据](motion.json) · [验证记录](verification.json)

`runtime.js` 冻结 SHA256 `AB58D11FDA53BF761BCD5AD53FA8A70C31006925A5EF5A677C6C35C9D0FCDEE6`。在 `fx-runtime/fx.js` 之后内联。`const p = window.SwordPreview.mount(container,{id,skill}); await p.ready`，其中 `skill` 为预览的 `candidates.json` 主动项。切换前 `p.destroy()`。两个播放器自行维护进度、镜像、速度、特效和声音，默认静音。支持 `play()`、`pause()`、`replay()`、`seek(ms)`、`step(±1)`、`getState()`。逐帧以关键姿态、换段与事件时刻并集为停点；原速、半速、四分之一速均按候选时间播放。原速可能跳过刷新间隔内的短帧。循环多留 470 ms 看收招，不计入技能时长。

复用本项目 `motion-v06/walk/walk.py` 和上游 B1 头脸、四肢、躯干绘制件，另做 38 个单手动作示意姿态；双手横斩用 `motion-v06/grand` 已通过的 49 个过渡与挥刀姿态。B07 抽取共同构形编成 579 ms 动作，249 ms 到达主斩；C04 独立保留 1200 ms，480–700 ms 深蓄力、829 ms 放刀。两者不涉及小拔刀 A/B 正式取舍。未取用外部资产。角色原图、五层拆件及正式动画均未改写。

`motion.json` 记录 30 条以 `ss_` 为键的轨迹，包括各段、取消窗、事件与 452 条关键帧（含末姿），脚点为位移基准，不等于鞋跟；表内手与剑尖是原始右向投影，左向显示仅水平翻转整个场景。指定的前后移距离按表，未细化的位移、跳高为动作示意。只展示条件满足时的完整动作轨迹；未实现真实抓取/碰撞、分支输入、伤害、命中结果或顿帧。木桩是量距参考，特效音效从单独的 FX 包触发，未传成功结果。未评估实战手感、真人听感、正式分层遮挡或正式动画清稿。未代选、未提交。

工程根目录依次执行（Python + Pillow、Node + Playwright、Edge；读相邻候选、FX 和原始动作包）：

```powershell
python -B .agents/plans/sword-soul-skill-options-20261225/motion-runtime/build.py
node .agents/plans/sword-soul-skill-options-20261225/motion-runtime/check.cjs
```

最终离线 Edge：30 组、114 段、147 事件、452 关键帧、505 停点通过，0 页面错误。验证同屏独立、切换声音和镜像、逐帧前后、重播、慢放、逐段与取消窗、逐姿位点、重置画面、反复销毁和 295 px 窄屏宽度；检查图像时关闭特效，比较不同姿态，避免把跨段持帧误判为静止。构建检查全部姿态不进入顶部标签或底部进度条；联验后将特效置于人物背后以免挡脸。[pixelcore 原倍与 4× 抽查](../../../tmp/sword-motion-runtime/shots/rounds/r01/sheet.png)仅供观察，非全项美术验收。token 用量或压缩阈值不可读取，无法精确判断 90%；公共交接由主会话维护。
