# M4 · 四选三装配与角色档候选

2026-12-25，D:\dnf，master `ffbfc53`。已完成隔离编译、规则与组合测试。只写本目录；正式工程、玩家存档、输入表、施放、HUD、全局存档版本和 Git 索引都未修改。当前正式入口不能按出四招。

## 交付与复验

从工程根目录运行，两条均于本机通过：

```powershell
python .agents/plans/m4/skill-loadout/verify.py
python .agents/plans/m4/skill-loadout/verify.py --battle
```

`verify.py` 在此目录新建临时副本，调用 `../skill-unlock/verify.py` 的 `prepare`、`apply_unlocks` 叠加 90 级、四招草表、解锁，再用本包 `apply_loadout(tree)` 应用 `skill-loadout.patch` 并复制 `SkillLoadout.cs` 至副本 `Assets/Scripts/Progression/`。`--battle` 额外应用 `../skill-runtime/skill-runtime.patch`。从副本导出 90 级、8 技能，PowerShell 7 的 `Add-Type` 编译 C#，`LoadoutTests.cs`、现有 `ProgressionM2Tests`、`WorldM3Tests` 均通过。副本及测试档在运行后自动移除。

## 主会话接入边界

- 角色共用一套，和装备预设及个人改键分开。`var build = service.CreateBuild(); var skills = service.Profile.skillLoadout;`，由 `CombatBuild.HasUnlockedSkill(裸 ID)` 判断学会。前三招按 `SkillPlan.csv` 的 `PreferredEmptySlot` 提示空位，不自动写档；已装配、被占位、未学和刃风均返回 `InputActionId.None`。`Choices` 按表显式固定，变更需同步更新并复验。
- 安全整备调用 `service.TrySetSkill(InputActionId.SkillSlotG, expected, next, out string message)`；`expected` 是确认时该格的裸 ID，空格传 `null`，`next=null` 表示明确卸下。重复、未学、非四招、非 F/G/H 动作和过期确认都拒绝。仅允许在安全界面展示整备操作。服务根据本角色所有 `AdventureSession.Active` 计数锁住写入，重试、暂停、离场写盘失败不解锁；同一服务的活动会话需正常 `LeaveDungeon` 才能解除，生命周期按现有游戏主线程执行。用现有 `TryCommitAtomic` 在副本改动，保存成功才换内存。
- 入战时冻结同一份 `build` 和不可变 `skills`，`skills.Snapshot(build)` 给 `BattleSimulation` 构造函数第 4 参，数组按 F/G/H 排序，空位 `null`。短按动作经 `skills.Resolve(action, build)` 得裸 ID 或 `null`。**本包未接入正式战斗入口**；主会话未来在 `Enter/EnterWorldRoute` 统一传快照，输入与 HUD 另审。`SkillSlotF/G/H` 沿用原 `Listed=false`，不放开键位。
- 顶层可选 `"skillLoadout":{"reserved.skill.f":"swordsman_whirlwind","reserved.skill.g":"swordsman_edge_storm","reserved.skill.h":"swordsman_skyfall"}`。缺字段即空，不发技能；空位省略，全空不写。解码检查结构、白名单、重复及角色已学列表；`ProgressionCatalog.ValidateProgress` 再经真实构筑校验，`ProfileStorage.WithCatalog` 在校验正式档、备份、临时档时共用。独立沙箱保持 envelope v2；已通知 `m4_save_v3` 最终仅由其升版。旧二进制重写实验 v2 档可能丢弃陌生字段，不要将实验档作为正式发行档。`slot-adapter` 与本包同改 `ValidateProgress`，合并时需同时保留装备和技能检查；v3 组已确认在其私有镜像处理。未在本包验证 v3、Unity、键盘实机或 UI。

## 场景证明

| 场景 | 已验证结果 |
| --- | --- |
| Lv1 → 20/40/60 → 80 | 未学拒绝，前三次只推荐 F/G/H，第四招不覆盖；手动将 G 招架换成刃风，切装备预设、重读后仍是旋风/刃风/天落。 |
| 四选三 | 四种舍弃 × 六种排位共 24 种，编码再解码后快照全部保持原顺序。复制、保存和外部改数组均不污染旧快照。 |
| 战斗锁与回滚 | 两场同时活动、重试、已退出一场、另一场离场保存失败都不可更换。占用临时档路径制造真实写盘失败，内存对象和正式档字节未变。清格保存重开不回填。 |
| 改键 | 追斩由 A 改 Q 并经输入 JSON 往返，角色档不变；F/G/H 既不能绑定也不能挪给守势，物理键仍解析为 `None`。 |
| 旧档和异常 | v0/v1/v2 缺字段读空。10 种 checksum 正确的异常档覆盖重复键、空值、重复技能、未知/带前缀 ID、非槽动作、物理键、错误类型、未学、等级造假。均读备份，损坏档及备份字节保留。 |
| 战斗组联调 | 模拟命令直接传动作解析出的裸 ID；已换下招架为 `NotEquipped`，同时送 G 和 F，运行时按装配顺序优先选中旋风。 |

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占目录约束在此记录交接，由主会话汇总。
