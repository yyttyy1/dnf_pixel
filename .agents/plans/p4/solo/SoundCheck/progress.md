# 视听选稿台独立验收

**2026-12-28 00:05 上海，正式版通过。** [正式入口](../../../../../Builds/暮铃镇-视听选稿台/index.html) 共 133 件，129 件与预览一致，移除 comparison.html，更新 desk.css 和南门三图。A/B/C 与 `Builds/暮铃镇-城镇界面三案-20261228-000215/` 同名风格原图逐字节一致。因样式变化已用 Edge 159 重跑全验：102 段实播、36 首循环、40 次图片解码、35 项选稿及中文清单下载和刷新恢复均通过，无浏览器报错、静音、削波或重复 PCM。真人听感待验。[正式报告 qa-a5uo1x](../../../../tmp/p4-soundcheck/qa-a5uo1x/report.json)，清单哈希 `a70af711859e0e98fcc982e34c6b242a2c751a88be5a21f477ef4ff0f32d92ab`。

2026-12-27 23:38 上海，临时预览 `.agents/tmp/p4-sounddesk/preview/index.html` 的 35 项已通过。运行 `node .agents/plans/p4/solo/SoundCheck/check.mjs --preview` 取证，见 [.agents/tmp/p4-soundcheck/qa-WRocBT/report.json](../../../../tmp/p4-soundcheck/qa-WRocBT/report.json)，134 件清单 JSON SHA-256 `74c592a1a6060e4c9fe5885767482987a46f4b54513eff2bb717e8cfeccfefc3`，包括预览用 comparison.html。

- Edge 159 在 file:// 实播 102 段；36 段配乐均跨尾继续。34 张配图实例及南门三版各预览/放大共 40 次图像解码通过，浏览器、媒体、资源错误 0。暮铃镇 A 8.462s 切 B 8.481s；叠播后全停两轨均归零；改选、取消、35 项含备注下载与重载通过。测试选项仅在隔离配置内轮选，不代表用户偏好。
- 102 段 PCM 唯一，无静音或削波。分声道峰值/均方根（dBFS）：配乐 −6.09…−3.00 / −20.56…−17.85；战斗 −4.32…−3.04 / −20.03…−16.66；脚步 −6.00 / −26.49…−21.37；界面 −17.00…−6.00 / −31.81…−19.56。66 段短音首尾样本均为 0；配乐首尾最大绝对值 0.220428/0.229248，跨尾最大差 0.022308，无异常接缝。真人听感另验。

终版用 `node .agents/plans/p4/solo/SoundCheck/check.mjs --compare qa-WRocBT`。若仅三张图变化、移除预览 comparison.html 或新增说明文档，则核全量哈希、复验南门界面点选与三图预览/放大；其他差异自动全验。

从工程根运行 `node .agents/plans/p4/solo/SoundCheck/check.mjs`，要求 Node 24、Windows Edge 或 Chrome，以及 `Builds/暮铃镇-视听选稿台/index.html`。每次在 `.agents/tmp/p4-soundcheck/qa-*/` 独立写报告、下载和截图。只通过本地 file:// 打开页面，使用临时用户配置，不访问真实浏览器档、游戏档或系统剪贴板。进程返回非零时看 `report.json` 的 failures。

- 清点 12 配乐、7 动作、4 脚步、11 界面及 A/B/C、对应资源和图稿；核 RIFF、PCM 去重、逐声道峰值/均方根、静音、削波、首尾样本。循环接缝跳变超过 0.01 且超过前后各 10 ms 最大相邻步长的 1.5 倍为异常；短音端点大于 0.02 或过低电平等列 review。
- 隔离无头浏览器以 CDP 鼠标实点取证，核对每段实际 `playing` 事件的来源与时长，跳至曲尾验证循环；三类短音抽验自然停播。切版、暂停、重播、音量、叠放、全停复位、改选和取消、重载恢复、含中文备注的 UTF-8 BOM 导出与预览逐项比对。城镇界面如随包交付，验 A/B/C 原图与放大图。
- 机器测量不等于真人听感，不替用户选稿。token 用量或压缩阈值不可读取，无法精确判断 90%。
