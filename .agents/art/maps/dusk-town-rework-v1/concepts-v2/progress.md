# 暮铃镇概念 v2｜2026-12-25

**完成，用户选定 [A 铃庭环街](concept-a.png)，保留圆形广场与开阔主街。[B 叠泉台街](concept-b.png) 归档。** 正式地面另见 [地表组](../production-a/terrain/progress.md)。

资料：[分析与蓝图](analysis.md) · [模型指令 A/B](prompts.md) · [构图参数](DECISIONS.md) · [A 复核](layout-a.png) / [B 复核](layout-b.png) · [路径与摘要](layout.json)。

**来源与复现**：2026-12-25，项目 `master` / `ffbfc53` 工作区。目视 `.agents/tmp/map-art-reference/` 的用户风格参考和当前 M3 反例，不取像素。脚本沿用 `../studies/{town,flora,houses,landmarks}.py` 原创研究画笔，重画铺地、退让门柱、熄灯、岸线等。依次运行 `python -B preview.py`、`python -B layout.py`（Python 3.13，Pillow 13，中文标注使用 Windows 微软雅黑）。内置生图工具不可用，未走 CLI 或付费 API；参考了 pixelcore 分层构图方法，不是该引擎渲染，无 WebGL 轮验结论。

**验收清单**：

- [x] 两版原生 640×360 与逐像素一致的最近邻 1280×720，无文字、人物、UI 烘入；六设施、双修复、裂墙及六处以上装饰分组可见。
- [x] 独立读取 CSV 与运行源码，核对十锚点、11 固定 + 1 条件矩形；两态可达格点 71,862 / 74,894。两案建议线路与九点最近提示通过。复核时并行修订的 scaffold 已补全桥口、裂墙和 HUD 区。
- [x] 终稿方向选 A。正式地表要求西岸常段水止 x60、硬岸止 x67，断口处补板覆盖 y240–256；南门翼柱硬轮廓须继续避开脚底带，不能直接搬研究图。
- [ ] 后续装配核对 Tiled 正交 8 px、外置 TSX、00–14 底层、15–21 状态、独立对象层；七差分透明边、钟停摆互斥、普通仅镇口、隐藏全灯与点灯人、营业开窗。
- [ ] 后续 Unity 复核 32 PPU、Point、无压缩、完整画布、六态截图、角色与门柱遮挡、交互提示与手感。路线只验证脚底连通，装饰可通行性和所有实机效果未验。

未改 Assets、Config、Unity 或提交。token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接限本文件。
