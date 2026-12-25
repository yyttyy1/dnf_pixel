# M4 已学技能 → 战斗构筑快照（隔离验证通过）

2026-12-25，D:\dnf，master。仅在 `.agents/plans/m4/skill-unlock/` 写补丁、复验脚本与测试；未应用正式工程，未触碰玩家档、按键、Unity、Git 索引或其他包。主会话已把实际施放和装配持久化分给对应组。

## 交付与合并

`skill-unlock.patch` 为叠在 `../level-cap/level-cap.patch` 和 `../skill-drafts/` 四表新增行之上的差分。只改 `Config/CharacterProgression.csv` 的四个等级标记与 `CombatBuild.cs`、`CombatBuildFactory.cs` 两个文件。继续由现有 `ProgressionService.AddExperience` 逐级调用 `RefreshUnlocks`，去掉 `skill.` 前缀并去重，经 `ProfileCodec` 的 `skills` 字段持久化。不新增发奖口，不把临时解锁提前写进内存。

- 独立合并：在已含等级补丁和技能草表的副本套用完整差分，再用现有导表器生成数据。上游 `LevelCapTests` 的“升至 90 仍只四技能”及 `level-cap/verify.py` 的“旋风引用非法”只适用于未接技能的基线，不能用其旧期望覆盖本层。
- 统一表合并：`../data-bridge/candidate/Config/CharacterProgression.csv` 已含八个技能标记，逐项核对一致；请只取 C# 部分，保留 Lv.20 腰带、Lv.80 耳环及其他同级变化。工程根目录只读预检 `git apply --check --include='Assets/Scripts/**' --whitespace=error .agents/plans/m4/skill-unlock/skill-unlock.patch` 实测退出 0。其他装备组若也改工厂构造式，人工保留 `new CombatBuild(LearnedSkills(profile))` 并合并装备逻辑。
- 给装配和战斗组：`service.CreateBuild().HasUnlockedSkill("swordsman_skyfall")`，或在战斗内查当前 `build.HasUnlockedSkill(id)`。传裸 ID；构筑只带当前职业、等级达到且档案已学的交集。`Clone()` 复制快照；升完级要在下一次安全整备重新生成构筑。无角色的 M1 构筑不授权新招，其原有四动作流程不依赖此 API。技能 ID 不等于输入动作。`true` 只表示已学，装配、地面空闲、MP、CD、招架前置须由战斗组继续判定。F/G/H 仍保留；四选三要显式装配，未装不放。

## 复验与结果

工程根目录 `python -B .agents/plans/m4/skill-unlock/verify.py`，实测退出 0。依赖 Python、Git、Node、PowerShell 7.1+；复用上游 `mirror` / `load` / `validate` 与现有导表器，在独占 `run-*` 中导出 90 级、8 技能并编译真实 C#；结束清理，加 `--keep` 保留本次副本。其他独立组可用 `u = runpy.run_path(str(M4 / 'skill-unlock/verify.py'))`，向自有的新空目录（绝对 `Path`）依次 `u['prepare'](tree)`、`u['apply_unlocks'](tree)` 后套自己的差分并在副本导表。

- `CombatCoreTests`、`ProgressionM2Tests`、`WorldM3Tests` 通过。`SkillUnlockTests` 验证 7,252 / 20,823 / 38,906 / 62,388 XP 前 1 点拒绝、达到阈值解锁旋风 / 招架 / 天落 / 刃风，校验 `HasUnlockedSkill && SkillTimeline.TryStart()` 组合；锁定时无施放与冷却。未实测新技能实际键入、战斗入口或 UI。未知、带前缀、其他职业、低级预填、大于门槛却缺已学记录均不授权。进房后升级、重试、原档列表改变均不污染旧快照。
- 真实 `GrantRoomClear` 配测试掉落一次从 Lv.1 到 90；独占 `.tmp` 使写盘失败，检查原文件、内存、技能不变。原号重试、重读、同号重领及换号重领、备份一致性均通过，8 项无重。
- 使用 `LegacyBridge.Prepare` 验 v0 新手、v1 三层已领、v2 三层已领且救援的合成旧档；二次迁移无重复。另跑四条新档组合。章节测试仅按现有两份台账回放 XP，调用真实 `TryCommitAtomic` 与 `AddExperience`，无新增章节发奖实现，未模拟战斗通关。七条均到 Lv.90；C3-04 失败回滚后未学、成功重开才可见天落。含 C2-H1 时招架提前到 `c3_c01_clear`，符合按等级解锁。

| C3-04 前已领隐藏 | 结算前 XP | 成功后 XP |
| --- | ---: | ---: |
| 无 | 36,869 | 42,769 |
| C1-H1 | 36,949 | 42,849 |
| C2-H1 | 38,319 | 44,219 |
| 两者 | 38,399 | 44,299 |

**边界：** C3-H1 在 C3-04 之后，按当前一次性台账，首领前最多 38,399 XP，仍差 507 XP。C3-04 是跨级点而非另设剧情锁。实测反例 `LIMIT`：人为构造 v0 Lv.10、无历史领取证据，若保留 1,880 XP 再领全额台账，则 1,880 + 38,399 会提前跨级。现有正式三层首通仅 270 XP，未证明这个合成档可自然获得。若要求任意历史档也不能提前学，主会话需裁定无凭据旧经验的迁移或显式剧情门槛；本组遵循 `skill-drafts/README.md` 不擅加奖励键或扣经验。

token 用量或压缩阈值不可读取，无法精确判断 90%；依独占目录要求，由主会话统一保存阶段交接。
