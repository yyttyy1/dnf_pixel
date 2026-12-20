# dnf_pixel 工作记录

2026-12-21 01:0x：项目从 `C:/Users/98166/WorkBuddy/2026-12-20-20-26-15/dnf_pixel` 移到 `C:/Users/98166/Desktop/dnf_pixel`；记录迁到 `.agents/`。新会话按 `AGENTS.md` → `.agents/HANDOFF.md` → `.agents/memory/MEMORY.md` → 最新 `handoff-*.md` 读取。

## 当前：1.0 原型（待画像素）

- 已完成（**未提交 git**）：`Config/` 四张 CSV + README；`Tools/export-config.mjs`；导出 `prototype/data/config.json` + `config.js`。导表 `--check` 通过、失败路径验证过（exit 1 不覆盖）。
- 下一步（用户原话：今天太晚，明天再绘制）：**像素小人走路 + 普通攻击**。
  - 帧名必须对上 `Config/Animation.csv`：`swordsman_idle`、`swordsman_walk_0..3`、`swordsman_atk_windup`、`swordsman_atk_strike`、`swordsman_atk_recovery`。
  - 计划原型：`prototype/index.html` + sprites/game 脚本；640×360 逻辑像素 ×3；A/D 或 ←→ 移动、J/空格 普攻；时间轴按导出配置跑（段 + 事件）；strike 段 35% 的 hitbox 打木桩（72×52 / offset 40,-30 / 伤害 12 / 顿帧 70ms，建议配伤害数字）。
  - 美术方向：像素小人帧动画主体 + 剑/特效程序化（第一版可接受）；走路 4 帧循环 110ms/帧。
- 未做：提交 git（等用户说「提交」；约定 = commit + push）。

## 待用户确认 / 后续

- 2.0 护石系统的三项待定：材料来源渠道、每职业护石池规模、形态改动具体数值（都在 `docs/` 文档里）。
