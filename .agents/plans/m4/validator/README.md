# M4 成长与首章权益静态校验

从仓库根目录运行（Python 3.10+，仅标准库）：

```powershell
python .agents/plans/m4/validator/validate_m4.py
python -B .agents/plans/m4/validator/test_validate_m4.py
python -B .agents/plans/m4/review/check_review.py
```

第一条命令读取 `../progression/` 成长草案、`../chapter-encounters/` 三张 CSV 和正式配置、源码，覆盖本目录 [report.json](report.json)，向 stdout 输出相同的 UTF-8 JSON。其余两条只做内存复核，模拟的坏数据不会覆盖报告、原表或源码。

`blocker` 失败或输入错误返回 1；只有依赖未解决时返回 0、状态 `dependencies_remain`。`ok=true` 表示本项静态条件满足；`false` 表示发现不符；`null` 表示未验。`summary.unverifiedDependencies` 是 `dependencies` 的子集，不计入通过项。运行时代码的 `evidence` 是正式文件路径、行号和源码线索；没有命中旧限制不能证明新实现可用。

## 2026-12-25 核对结果

32 项中 25 项通过，0 个阻断，7 项依赖（含 3 项未验）。成长草案 Lv.1–90 累计 76,433 XP，前九行兼容 M2，至 Lv.10 需要 1,880 XP。遭遇 C1-01 至 C1-04 精确为 60/120/190/280，C1-H1 另计 80。旧复核报告反映的是修表前快照。

`chapter1-experience-ledger.csv` 是唯一发放数值来源。路线表按 `(Route, Step)` 还原 27 行，核对 9 个必经键、入口、顺序、触发和发放方式。`direct` 对应台账原触发，只有桥钟第 3–6 步允许 `backfill` 与 `claim:route_survey`。`once` 键按集合推演，隐藏救援不能出现在必经步骤。

| 路线 | 入口 | 出发后 / 首通后 / 章末 | 加救援 | 依次已领 0–4 个中段键时补差 |
|---|---|---|---:|---|
| standard | mountain_trial | 1,180 / 1,460 / 1,880 | 1,960 | 无补领 |
| bridge | sentry_route | 1,180 / 1,460 / 1,880 | 1,960 | 690 / 570 / 420 / 230 / 0 |
| clock | bell_gate | 1,180 / 1,460 / 1,880 | 1,960 | 690 / 570 / 420 / 230 / 0 |

两条捷径各枚举全部 16 种已领子集，包括非连续组合；补齐后再次勘察或按原键回访的 XP 增量为 0。此处只验证表和集合计算，不能证明游戏实际触发、掉落、回访或存档行为。

- 正式文件中可见四项差异：成长表 Lv.10 门槛仍为 0；`Skill.Id` 缺 4 个解锁；`Recipe.UnlockFlag` 缺 `recipe.forge_steel`；`ProgressionService`、`ProfileCodec` 和 `Tools/export-config.mjs` 仍有 Lv.10 上限。移除旧限制后仍需运行升级、导表和存档回归。
- 未验三项：正式章节图与路线可达性、通用任务/捷径领取事务、三线隐藏救援与 80 XP 原子提交。`../level-cap/`、`../claim/`、`../integration/` 的隔离结果不替代正式接入证据。
- 此工具只查成长草案中技能 ID、配方解锁标记的存在性，不验证装备槽、功能解锁或动作资源。完整引用检查由 `../content-node/` 样机和正式导表器另行负责，不在这里计入通过数。
