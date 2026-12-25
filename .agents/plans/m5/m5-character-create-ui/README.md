# M5-A 创角隔离候选

[在浏览器打开角色名册](../../../tmp/m5-character-create-ui/index.html) · [创角截图](../../../tmp/m5-character-create-ui/create.png) · [状态表](state-transitions.csv) · [实测回放](replay.json)

选「秋霜」或新建剑士，预览装束、填写角色名、核对摘要后确认。按 Tab 移动焦点，方向键切装束，Enter 确认按钮，Esc 返回。勾选右下角模拟写入失败后提交，关闭再重试。删除会二次确认；从「已删除」恢复时保留相同的角色 ID。候选为单页内存模拟，刷新还原演示名单。

- 名字按 NFC 去除首尾空白后允许 1–12 个文字、数字、下划线、中点或短横线；重复按 NFKC 和小写比较。拒绝控制符与路径分隔符。此为候选校验，尚未冻结正式档案格式。
- 仅用 [H11 已通过预设](../../selections/hero/progress.md) 在 [城镇运行时](../../m4/play-town-hero/progress.md) 使用的 `base`、`sleeve`、`sword`、`both`，只取 `outfit-motion-v01/manifest.json` 指向的 `i00` 单姿。背景为 `districts-v02/world.png` 钟楼裁图。不会创建装备实例或修改属性。
- 创房组读取 `window.CharacterSelection.current()`，返回冻结快照 `{CharacterId, Name, ClassId: 'swordsman', AppearancePresetId}` 或 `null`。选择已有角色或确认创建成功后，`window` 触发 `character-selected`，`event.detail` 同结构；删除已选角色后发 `null`。此接口仅同窗口，两个独立预览尚未汇合。
- 无联机或正式写盘，没有接入存档、设置、战斗和游戏时钟。正式接入仍等 M4-D、旧档迁移、可恢复删除与多角色落盘边界确认。

在项目根执行 `python .agents/plans/m5/m5-character-create-ui/verify_replay.py`：Python + Pillow 由既有图集构建本地页面，Node + Playwright + Edge 离线驱动键鼠，生成同目录 `replay.json` 和独占临时目录的桌面、窄屏截图。只构建页面时执行同目录 `build.py`。
