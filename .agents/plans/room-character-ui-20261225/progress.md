# 创房与创角界面规格进度

- 状态：候选规格已完成，未接入正式工程。
- 只读核对：`docs/版本详细计划书-v1.md` §6.5、§7、§8、§9；`docs/M2养成闭环与存档.md`；`Assets/Scripts/Progression/ProfileModels.cs`；`ProfileCodec.cs`；`ProfileStorage.cs`；`ProgressionService.cs`。
- 现有证据：当前 `GameProfile` 没有角色显示名/多角色槽位；`ProfileStorage` 默认单一 `save.json`；M5 计划先做两人、一个普通敌人和一个首领阶段。
- 已产出：`proposal.md`，包含创角流程、字段校验、存档迁移边界、创房等待状态机、房主权限、错误路径和验收清单。
- 未做：正式工程改动、网络实现、存档格式升级、角色美术制作、玩家档写入、选稿或 Git 提交。
