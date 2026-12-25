# M4 原创背景音乐 · 规划交付

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。按[调度](../../dispatch.md)和[版本计划 §6.5、§9.2](../../../../docs/版本详细计划书-v1.md)交付 [scenes.md](scenes.md)：三类原创氛围、循环边界、按场景选曲与切换表、混音规则和后续实机试听单。只写本目录两份文档；未制作音乐或旋律、查找现成音乐、改代码或存档、启动 Unity 或提交。

**已静态核对**（19:42:55 六包版与九站候选）：

- 对照 [CombatConfig](../../../tmp/m4-play-build-next/Project/Assets/Data/CombatConfig.json) 的 `chapterRooms`、[ChapterSession](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Progression/ChapterSession.cs) 的 `WorldBoss` 和 [CampaignTables](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Adventure/CampaignTables.cs) 的 `EncounterKind`。只读脚本复核 16 个节点，12 个普通/精英、4 个首领 ID 和名称均与表相符；三组循环目标的秒数 × 48000 与末端排他帧数相符。
- 按 [Campaign](../../../tmp/m4-play-build-next/Project/Assets/Scripts/Adventure/Campaign.cs) 的 `InTrial / Practice / Battle` 顺序复查出战、结算、练习重开和旧塔回访；结合 [TrialEnding](../../../tmp/m4-play-build-next/Project/Assets/Scripts/SoloTrial/TrialEnding.cs) 与 [九站交互](../play-town-actions/CampaignTown.cs.in) 确认结局写失败仍在试炼、镇内交付失败仍在镇内。切场只读最终状态。实际单房先回镇，连续直切是后续模拟用例。
- 已对齐[设置组](../play-settings/contract.md)的 `ApplyMix`、暂停 35% 续播与 `M` 只切音效，以及[音效组](../play-sfx/events.md)的 A 级预警放行通知。音乐不重复消费战斗队列。

**待后续分派**：三曲原创制作、来源与版本登记、独立状态回放、单一汇合组新副本接线及有声设备实听。现有构建没有背景音乐；时长、淡变、让位及暂停听感均未验证。token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主会话统一保存。
