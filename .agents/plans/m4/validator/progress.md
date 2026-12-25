# M4 成长与首章权益校验 · 2026-12-25

状态：修表后复核完成。只写 `.agents/plans/m4/validator/`，未改正式配置、运行时、其他组交付或存档，未提交 Git。

## 已执行（工程根目录，Python 3.13.2）

- `python .agents/plans/m4/validator/validate_m4.py` → 退出 0，[report.json](report.json) 为 `dependencies_remain`，32 项、25 通过、0 阻断、7 依赖（其中 3 未验）。[README.md](README.md) 说明返回码、各项证据和范围。
- `python -B .agents/plans/m4/validator/test_validate_m4.py` → 退出 0，5 组通过。内存 fixture 包括乱序合法表、丢行/重步/错入口、假补领奖励、重复和未知键、跳过房仍要求通关、隐藏混入、XP 区间/双发/漂移、未知敌人、总额不变但移后 40 XP，以及旧上限移除后转为未验。
- `python -B .agents/plans/m4/review/check_review.py` → 退出 0，原数据和精确 XP 变体均无阻断；两捷径补差均为 690/570/420/230/0。复核脚本未改，旧快照保留。

## 五项旧固定失败的处理

- `routes.skipped_rewards_reachable` 已改为读取 27 行路线表，按标准线四键枚举两条捷径各 16 种已领集合，补后回访不重复。三线必经均为 1,880，隐藏另加 80。五个遭遇的精确 XP 全部与台账一致。
- `runtime.level_cap` 检查正式升级、存档、导表代码的上限，检出旧限制时列出位置；未命中则未验。正式表 Lv.10 门槛、四个技能和 `recipe.forge_steel` 缺失另列三项依赖。
- `runtime.chapter_graph`、`runtime.quest_claim_api`、`runtime.hidden_xp_atomic` 保留正式文件证据并标为 `ok=null`，待正式入口回归；未用隔离样机代替游戏集成或 Unity 测试。

token 用量或压缩阈值不可读取，无法精确判断 90%；本任务仅允许写入独占目录，项目交接由主会话汇总。
