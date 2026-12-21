# dnf_pixel 工作记录

2026-12-21 01:0x：项目从 `C:/Users/98166/WorkBuddy/2026-12-20-20-26-15/dnf_pixel` 移到 `C:/Users/98166/Desktop/dnf_pixel`；记录迁到 `.agents/`。新会话按 `AGENTS.md` → `.agents/HANDOFF.md` → `.agents/memory/MEMORY.md` → 最新 `handoff-*.md` 读取。

## 当前：1.0 原型（Unity 工程已建，剑魂 idle 首版完成）

- 2026-12-21 19:45：本机工作副本在 `D:/UnityWork/dnf_pixel`；远端 `origin` = https://github.com/yyttyy1/dnf_pixel.git（`master`）。克隆/推送需走本机代理（见日志）。
- 2026-12-21 19:55：仓库根创建 Unity 2022.3.62f3 2D 工程（`Assets/`、`Packages/`、`ProjectSettings/`），来源 2D 模板；`.gitignore` 已加 Unity 忽略项；批处理首次导入 exit 0 无编译错误。提交 `5599c9a` 已推送。
- 2026-12-21 20:15：**剑魂 idle 帧完成**（随本次提交）：
  - 4 帧 64×64 RGBA：`Assets/Art/Characters/Swordsman/Idle/swordsman_idle_0..3.png`（+ Unity `.meta`：Sprite/Point/无压缩/PPU32/FullRect）。
  - 生成脚本：`python Tools/art/make_swordsman_idle.py`（纯标准库，改像素后重跑即可）。
  - 配置：`Config/Animation.csv` 的 `idle` 改为 4 帧 200ms 循环，已导表并通过 `--check`。
  - 预览页：`prototype/preview_swordsman_idle.html`（6x 动画舞台 + 1x/3x 实际尺寸对照 + 4 帧序列）。
  - Unity 像素导入规范：`Assets/Editor/PixelArtTextureImporter.cs`（`Assets/Art/` 下自动 Point/无压缩/PPU32/FullRect/Clamp）。
  - 造型：银白长发 + 黑金长大衣 + 蓝腰带 + 深红羽翼 + 红瞳 + 右手光剑（像素勇士 Q 版比例 + 迷你剑神特征）。
  - 待用户看效果并提修改意见（比例/配色/眼睛/羽翼等）。

## 下一步

1. 按用户反馈迭代 idle 细节（如需可加头发/腰带随动帧）。
2. 走路 `swordsman_walk_0..3`（110ms/帧，4 帧循环；帧名对照 `Config/Animation.csv`）。
3. 普攻三段单帧：`swordsman_atk_windup`（200ms）、`swordsman_atk_strike`（140ms）、`swordsman_atk_recovery`（180ms）。
4. 之后组装 1.0 Canvas 原型（或改走 Unity 场景）：640×360 逻辑分辨率；A/D 移动、J/空格 普攻；strike 段 35% hitbox（72×52，offset 40,-30，伤害 12，顿帧 70ms）打木桩。

## 待用户确认 / 后续

- 2.0 护石系统的三项待定：材料来源渠道、每职业护石池规模、形态改动具体数值（都在 `docs/` 文档里）。
- 1.0 原型最终跑在 Unity 场景还是先保留 HTML5 Canvas 原型（已建 Unity 工程，待确认）。
