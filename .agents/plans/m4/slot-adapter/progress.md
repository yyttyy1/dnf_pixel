# M4 四槽迁移与十二槽预设｜隔离复验通过

2026-12-25，`D:\dnf`，`master` / `ffbfc53`。本组只写 `.agents/plans/m4/slot-adapter/`。正式配置、脚本、Unity 场景、玩家档和 Git 均未修改。已通知存档与合表组；此记录供主会话汇合。

工程根目录执行（Python 3、Git、Node、PowerShell 7.1+）：

```powershell
python -B .agents/plans/m4/slot-adapter/verify.py
```

实测退出 0。`--keep` 留下一个可检查的 `run-*` 副本；默认仅清理本次生成的唯一副本。先用独立进程编译旧四槽编码器生成合成档，再给同一私有镜像套下列补丁，导表和编译新规则后读旧档。所有测试档、临时档和备份均指定隔离目录。早期 `run-base`、`run-edit`、`run-ii0g9sv0` 是本地调试镜像，递归清理被自动审批以策略阻止为由拒绝，已排除在版本管理之外，交付和复验均不依赖它们。

## 交付及接入顺序

1. 在未改的基线上先套 `../level-cap/level-cap.patch`，再套 `slot-adapter.patch`，再套 `../save-v3/save-v3.patch` 和 `../save-v3/save-v3-tests.patch`。槽位补丁没有自己的封套，不能单独用于写档。复验输入 SHA-256 前 12 位：level-cap `97DDB335D03F`、slot-adapter `0414186DC39A`、save-v3 `152A240E84B4`、合表组完整 CombatConfig.json `80E43C76916C`。
2. `slot-adapter.patch` 含 8 个已有文件。`CombatConfig.equipmentSlots[]` 读取 `slot/name/group/level/unlock/legacySlot`。`EquipmentPreset.Slots` 按 Slot.csv 次序，`Get/Set/Canonical/Contains` 供旧入口和新界面复用，`accessory` 是 `necklace` 的兼容属性，不另存一份。旧枚举里的 Accessory 数字 3 留空、Head 改 Shoulder、补 Belt；实际读写用字符串。
3. `ProfileCodec.Validate` 拒绝单预设重复与悬空实例。`ProgressionCatalog.ValidatePreset` 检查物品类型、槽位、物品等级、槽位等级和解锁标记。`ValidateProgress` 校验全部预设，`CombatBuildFactory` 只计算合法的当前预设，空值跳过。`ProgressionService` 接入装卸、切换以及自定义存储的校验。M2/M3 两个 Game 的 `IsEquipped` 改用实例引用判断，未做 HUD 布局。
4. `slot-schema.mjs` 可直接放至 `Tools/`，供 `slot-export.patch` 或合表组导表器调用。`buildEquipmentSlots(loadTable, progression, fail)` 返回 12 行；`validatePresets(loadTable, items, fail)` 只验满配模板中物品定义 ID 与槽位，不给角色发装备、不用定义 ID 代替实例 ID。`slot-export.patch` 是 level-cap 之后的独立导表差分，使用装备组候选稀有度和第 6 节装备数量下限；**完整合表器已经复用同一模块，不重复套此差分**。单项导表保留旧图纸关系，只投影装备和对应的等级解锁，不承担章节首胜图纸导表。C# 实测直接用 `../data-bridge/candidate/Assets/Data/CombatConfig.json` 完整候选。

## 已验结果

- 导表：单项 90 级、20 件装备、12 槽；Unity/网页槽位与 `equipment/Slot.csv` 逐项一致。完整候选与单项导出槽位、物品（不含 RecipeId）、效果一致。15 个错误样例均失败且未覆盖三份已有导出，包括旧 accessory 混入正式槽列、解锁缺失/重复/错级、错误分组、别名、空模板格、材料或实例号冒充装备定义。
- `ProgressionM2Tests`、`WorldM3Tests`、`SlotTests` 通过。`LegacyFixtures.cs` 在旧编码器生成 v0/v1/v2 和合成高等级 v2；v0 无原预设，保留旧起始武器回退，不推断项链。v1/v2 两套预设共用 +2 武器，两条相同定义但 ID 不同的项链不串号。原档打开不写盘；首次成功保存写 v3，`.bak` 与原字节一致；重读字段、实例、强化和世界进度保持。旧档按原等级补 `Slot.csv` 权限，不重发物品、技能、图纸。Lv.2 `equipment.accessory` 沿用，`equipment.necklace` 仅兼容别名；Lv.10 头肩用 `equipment.head`，Lv.20 腰带、Lv.80 耳环使用合表候选。
- 12 槽全部装卸；9 个带锁槽分别验提前一级、物品自身低门槛仍不得越级、缺标记拒绝、达到条件可重试。Lv.10 头肩不允许直接穿 Lv.30 锻钢肩甲。三套模板依次装入 A、B、A，36 个引用逐项重读，共享同一戒指实例不额外占格。全部属性和效果与装备组 `verify.py:power(..., rank=0)` 独立计算一致。卸空 A 后只剩等级基础属性，B 仍完整。
- 重复、悬空、错位、无效非激活预设均拦截；校验和正确但物品错槽、v3 非激活预设缺解锁均回退有效备份，不调用旧档回填。模拟保存失败不污染内存或请求记录，同号可重试。

## 汇合边界

- 与 `skill-loadout` 同改 `ProgressionCatalog.ValidateProgress`，统一接入需保留技能和装备两路检查。旧权限回填依赖 v3 组在 `ProfileStorage.TryRead` 解码后、语义校验前调用 `catalog?.BackfillLegacySlots(profile)`，仅 v0–2；裸 `ProfileCodec` 不读取配置。v0 缺失序号的修复由统一迁移组负责。
- 两套玩家预设保留，三个模板是三种构筑，不自动创建第三套存档。无新增奖励入口、容量、强化、升阶规则或物品表；满包发奖、rank>0 数值、技能组合与首胜联调另验。旧 M2/M3 HUD 仍硬编码四槽，需后续按 `equipmentSlots.group` 分组并显示等级锁；本轮 C# 编译范围为 Combat/Progression/World 和必要 Input，两个 Adventure 入口仅验证差分可应用，未跑 Unity 或实机。

token 用量或压缩阈值不可读取，无法精确判断 90%；本目录为独占写入边界，阶段交接由主会话统一汇总。
