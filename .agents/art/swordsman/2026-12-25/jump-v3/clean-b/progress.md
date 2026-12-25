# H5 · B1 单跳清稿候选交付 ｜ 2026-12-25

- 仅写 `D:/dnf/.agents/art/swordsman/2026-12-25/jump-v3/clean-b/`。读取 H5 的 `skeleton.json` / `samples.csv` / `ticks.csv`，复用 H7/v02/B1 的头与眼、B 的色板、裤衣与靴形。鬓角来源已经冻结，不再修改。手工按像素网格清出 36 个 20 ms 姿势：预压、蹬离、顶点、下降、探地、落地缓冲、可中断回正；保持近 90° 侧身、约 1.81 头身、短竖单眼、可辨肘膝、单手握剑。没有效果烘焙或空中攻击。
- 主预览 `[姿势条](review/poses.png)` / `[原地 36 姿势](review/native.png)`；回放 `[原地无规则](review/local.gif)`、`[规则高度](review/rule.gif)`、`[三倍慢放](review/rule-slow.gif)`、六条 `[规则移动跳](review/move-forward.gif)` / `move-left.gif` / `move-diagonal.gif` / `move-depth.gif` / `move-turn.gif` / `move-stand.gif`。接地 `[邻帧叠图](review/onion.png)`，顶点和接地 `[五件重组](review/parts-280.png)` / `parts-560.png`。
- 36 × 5 张真透明 RGBA 和 36 × 5 二值可见蒙版，统一原生 256×192。导出、重开 PNG 和各帧重组差异均为 0；调色板与 Alpha 检查通过；头、表情逐像素引用 B1 并随头锚移动。逐帧记录在 `frames.csv` 和 `anchors.json`，源稿在 `source/`。`README.md` 载有来源、一次重建命令和完整限度。
- `python -B .agents/art/swordsman/2026-12-25/jump-v3/clean-b/source/export.py` 完成，退出 0。清稿帧名共 36（最后零时长闭合），动画 `jump` 持帧总计 560 ms，落地 `recovery` 140 ms。高度沿用 `48·sin(πt/560)`，峰值一次；规则曲线实际最大 47.991608 px。接地双鞋独占像素底边 `(120,180)` / `(144,179)`；540→560 ms 邻帧、规则高度 540→566.67 ms 检查已通过。
- 只读对照 `ticks.csv` 6 条 × 69 步，414 行；原地、向前、向左、斜向、纵深和掉头轨迹均通过既有规则数据的高度、落地、朝向、影子断言。图中角色高度每帧只叠一次；移动预览取实际移动轨迹，地影留地面。完整输入哈希、帧哈希和行程摘要写在 `checks.json`。
- 未改任何 H5/H7 输入、正式工程、玩家档、共享脚本、Unity 场景或 Git；不代表 Unity 接入、缩放过滤、输入打断或真人手感已通过。Pixelcore 参考了本地 `SKILL.md` 中按原生像素、角色关节、分色拆件和 1×/放大检查的流程；本任务使用项目既有 Pillow 工作流，没有引入 WebGL 或其它人物风格。
- 结论：`clean-b` 是可复验的独立候选，交主会话审像素和轨迹；接游戏、角色回正调度与 H4/H6 真实衔接继续由主会话负责。token 用量或压缩阈值不可读取，无法精确判断 90%。
