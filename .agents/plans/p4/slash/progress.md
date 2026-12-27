# 09 · 剑技道场十招剑光 · 2026-12-26

[透明图集](Resources/P4/slash/skills.png) · [逐帧预览](preview.png) · [原创招式源稿](blades.js) · [重建脚本](build.mjs)

与 sword 组约定 `Resources.Load<Texture2D>("P4/slash/skills")`。RGBA 768×1280，6 列 10 行，单格 128×128，朝右，命中锚点 (64,64)。请用 Point、NPOT None、Max Size ≥2048、无压缩无 mipmap。行列从左上零起，Unity UV `new Rect(col/6f, (9-row)/10f, 1f/6, 1f/10)`。行序：斜斩、突刺、上挑、落斩、回环斩、横扫、震地、交叉斩、风刃飞行、月轮终结。按 20fps 设计，0 起手、1 命中、2 展开、3–5 衰减，播完隐藏；仅第 8 行（风刃）六帧循环。

根目录 `node .agents/plans/p4/slash/build.mjs --check` 复制 pixelfx 绘制内核与工具到 `.agents/tmp/p4-slash/engine`，检查并重制最终合图。参考工具自带 double-slash、heavy-cleave 的发光节奏；招式几何、轨迹、配色与火星按道场重写，未导入其图像、人物或配方。三轮渲染检查，修正交叉斩越界、命中偏移和末帧残影。工具 10/10 通过，无警告，风刃循环接缝和一次性清空通过。60 格逐格有内容、外缘透明、同招无重复帧、命中帧覆盖中心。最终 SHA-256 `b8e1b420435943ccadb819e3105950c8f5306589ec70e9f542414d476846f4f2`。

本包未启动 Unity，接线、运行时缩放与节奏由主会话及道场组联验。本次为任务组自主定稿，可继续修改。token 用量或压缩阈值不可读取，无法精确判断 90%。
