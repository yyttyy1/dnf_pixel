# 创房状态与接口

| 状态 | 进入与操作 | 转移与恢复 |
| --- | --- | --- |
| `room-list` | 初始化三间演示房；可刷新、创建、加入、模拟过期或注入一次故障 | `create-form`；公开房直接到 `lobby`，密码房到 `join-password`；已满禁用 |
| `create-form` | 房间名 1–16 字、可选密码 1–12 位；模式 `lan`、入口 `C1-01`、人数 2 固定；房主可改名、设密或清除旧密码 | 创建或修改成功到 `lobby`；修改清空双方准备；取消/ESC 回来源，失败可重试 |
| `join-password` | 按 `RoomId` 加入；输入框遮蔽；错密清空重试 | `lobby` 或 `error`；取消到 `room-list` |
| `lobby` | 本人准备/取消；演示按钮模拟另一席加入/离开/准备；房主可编辑、关闭、开始，客机可退出 | 仅满 2 人且双方准备，房主确认进入 `started`；房主关闭房间时客机到 `error`；主动离开回列表 |
| `error` | 显示错误和返回操作；有可恢复步骤时提供重试，错误输入不变更房间 | 回 `create-form` / `join-password` / `room-list`；编辑时直接返回列表会关闭本人房间 |
| `started` | 双人状态已锁定，拒绝再次开始及修改 | 仅显示模拟完成；返回列表释放房间，不进战斗 |

- `room.js` 的 `RoomFixture` 用编号索引内存 Map。`create/join/read/list` 只返回脱离内部对象的快照，不返回密码；重名允许、编号冲突拒绝。`ready/edit/start/leave` 校验席位或房主权限。演示专用 `inviteDemoPeer` 用本机假客机入队，不作为正式协议。
- `app.js` 创建/加入时读取 `window.CharacterSelection.current()`，无此对象时才使用同形状隔离桩。快照形状 `{CharacterId, Name, ClassId:'swordsman', AppearancePresetId}` 或 `null`；只采角色 ID 与展示名，按会话玩家区分本机编号相同的两名角色。未选或非剑士返回 R19。进房后不切换角色，重新选角需先离开大厅。
- 状态、键位、画面和声音设置互相隔离，无存档写入。工具内“开始”只验证锁定：不操作战斗 tick，不派发奖励，不修改角色世界进度。
