# M5-A · 创角与创房离线联验已交付

[双击打开主菜单](../../../tmp/m5-lobby-join/index.html) · [联调状态与错误恢复](README.md) · [Edge 回放记录](replay.json) · [桌面大厅](../../../tmp/m5-lobby-join/ready-1140.png) · [窄屏大厅](../../../tmp/m5-lobby-join/ready-390.png)

- 依据版本计划 §7.1、9.3，复用[角色名册](../m5-character-create-ui/progress.md)与[创房界面](../m5-room-create-ui/progress.md)的源码和内存房间模型。主菜单 → 创角/选角 → 创房或加入 → 准备 → 模拟开始、退出或关闭，同窗读取 `CharacterSelection.current()` 并监听 `character-selected`。无选角时禁止合作，不使用默认角色替身。
- `node .agents/plans/m5/lobby-join/replay.cjs` 重建后完成 Edge 离线回放：1140×820 键盘 36/36、390×820 鼠标 36/36，页面报错及非本地请求均为 0。已查看创角、列表、就绪和满长名字 8 张截图。自动检查覆盖选角编号、外观、空名册、取消、失败恢复、房主权限、准备锁、客人退出与关闭后的席位释放。两个输入路径使用同一组场景。
- 仅本页内存、固定双人和第一章演示节点。真人键鼠手感、正式角色存储与迁移、双端联机均未验收。M4-D 和 M5-A 通过并冻结档案、奖励与设置边界后才能启 M5-B。未动原包、正式工程、正式配置、个人设置、玩家档、游戏时钟或数值，不提交 Git。
- 本组仅写 `.agents/plans/m5/lobby-join/` 和 `.agents/tmp/m5-lobby-join/`。token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主协调维护。
