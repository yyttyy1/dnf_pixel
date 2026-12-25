# m5-character-create-ui · 隔离候选已交付

[名册入口](../../../tmp/m5-character-create-ui/index.html) · [说明、复跑与选角接口](README.md) · [状态表](state-transitions.csv) · [回放](replay.json) · [桌面截图](../../../tmp/m5-character-create-ui/create.png) · [窄屏截图](../../../tmp/m5-character-create-ui/mobile.png)

- 按版本详案 §7.1 / §9.3 完成角色列表、创角、四套 H11 预览、名字校验、确认/取消、失败重试、删除确认及恢复。角色与备份只存候选内存。
- `python .agents/plans/m5/m5-character-create-ui/verify_replay.py`：离线 Edge 实际键鼠回放 24 步通过，0 浏览器错误。覆盖四套预设、重名/空白/非法/超长、创建和删除失败保护、恢复后同一 ID、角色事件和刷新重置。未对正式读写、跨重启、真人输入、房间汇合或真实联机作结论。
- 已将 `CharacterSelection.current()` 与 `character-selected` 的字段及空选角事件告知创房组。待单一汇合组联验。未改正式工程、原始资产、配置、玩家档、数值或时钟，未提交。精确上下文用量和阈值不可读，统一交接由协调组维护。
