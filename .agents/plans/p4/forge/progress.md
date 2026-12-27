# 32 · 装备工坊

2026-12-26 上海。将 `Runtime/ForgeBook.cs`、`Runtime/ForgePage.cs` 放入战役运行程序集，`Resources/P4/forge/items.png` 以原尺寸 192×96、Point、无压缩、NPOT None 导入。父页在 900×450 逻辑画布调用 `DrawForge(Rect area)`；复用战役 `CampaignHud` 的字体、物品说明、蓝图和材料预算。无额外生命周期。

左边 20 件装备，点图标选择；重复物品可按背包编号切换。右边显示基础效果、当前预设同槽装备和使用 `CombatBuildFactory` 比对的实际增减。优先推荐已有无损提升或可填补空槽的装备，减血、增伤等代价另列。成品掉落和配方材料均可点选，区分首通保底、首次抽取概率、补打及已结算。图纸和材料齐备后可核对消耗，确认制作或升阶；目标以实例 ID 锁定。实际穿戴、卸装、切预设、制作与升阶统一调用 `ProgressionService`，失败重试保留同一制作请求号，角色档更新后重算。

[图标预览](preview.png) · 前 15 张取自本项目 I1（其中武器和上衣取 rework-v02），另绘 16 张；`python -B .agents/plans/p4/forge/icons.py` 依冻结 B `CombatConfig.items` 次序重建，今后增删或调整项目次序需同步重排图集和网格。仅装备、材料图标展示，角色服饰由衣橱管理。

`python -B .agents/plans/p4/forge/verify.py` 已通过：Unity 2022.3.62f3 Mono + Roslyn 联编冻结 B 和本组运行源码；真实配置配合内存档验证 20 件装备预览、14 次制作和穿戴、重复制作拒绝、2 次升阶、切预设后升阶肩甲攻击差 +62、随机首通与补打来源、写入失败回滚。未操作玩家档，未运行 Unity / Player；合包后的 IMGUI 点击、字体、缩放和音画仍待验。token 用量或压缩阈值不可读取，无法精确判断 90%。
