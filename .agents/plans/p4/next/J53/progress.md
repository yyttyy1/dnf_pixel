# J53 · 剑士试衣镜站街与左右转身

2026-12-26 · 可调用入口已交龙，离线回读校验完成。[逐帧对照](compare.png) · [检验记录](verification.json)

- `index.js` 导出 `window.J53`，数据同 `index.json`。所有 PNG 相对 J53/，同 J47 顺序：`body → sleeves[s].back → weapons[w].image → sleeves[s].front → hands`。空手 `none` 是透明图。
- `i00…i05` 分别从 0、700、880、1280、1350、1460 ms 起，按 `durationMs`（同 `holdMs`）循环，共 1680 ms。`i02` 起手和剑随呼吸下移 1 px，`i03`、`i04` 眨眼。256×192，32 PPU，pivot (128,192)，脚底 (128,179.5)。
- 原稿斜侧朝右，朝左以画布中心翻转，像素 x′=255−x。只提供左右两向。IdleV2 与 outfit-motion-v01 无同姿正背面，旧 3D 校准视图及跳跃、战斗侧向稿不作站街方向。
- 来源：原工程 `Assets/Art/Characters/Swordsman/IdleV2` 六帧经 `.agents/art/swordsman/2026-12-25/outfit-motion-v01` 分件（`poses.py` 调用 H11 生成 `UpperBody-wide`）；复用 `.agents/art/production-v1/I1/rework-v02/blades` 四种整剑与补底，按 J47 i00 的前后袖和手指遮挡拆分。为避免后四帧空手时原剑边缘残留，旧刃跨过的膝和靴沿用 I1 修复后的静态原位。保持工程逐帧格式，按 PixelCore 原格、轮廓、锚点与时间检查。
- 与 J55 对齐：分层原色，按原图路径在合成前应用肤色。无攻击、移步或技能帧；本包只提供图片和时序。

复现：在本目录依次执行 `python -B build.py`、`python -B verify.py`、`python -B compare.py`（Pillow，预览文字用微软雅黑）。已实际在 Node VM 执行离线 JS 并对照 JSON。回读 61 张二值透明 RGBA 图，原向 60 组重组均不同，60 组逐层镜像与整图翻转等值。6 张作者原帧与上游 base 图逐像素相等，i00 十张与 J47 等值，4 张原装持剑与 I1 相等；核对 96 处剑上坐标及空手下肢各帧稳定。核看原格及 4× 眨眼与握柄。试衣镜交互、肤色联验归主会话和 J55，未在此包中声称完成。

本任务按独占边界只写 J53/ 和 `.agents/tmp/p4-j53/`。token 用量或压缩阈值不可读取，无法精确判断 90%。
