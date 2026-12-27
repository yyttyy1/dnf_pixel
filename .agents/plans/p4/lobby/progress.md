# 双人大厅 · 2026-12-26 上海

`Runtime/LobbyPage.cs` 在 `DnfPixel.Adventure.M4Game` 内提供 `DrawLobby(Rect area)`（900×450 组内）、`TickLobby()`（Update，失焦也调用）及 `CloseLobby()`（离页、切页、销毁）。同时接入 `lan`、`duel` 和 `roster` 的 Runtime，昵称默认用 `RosterName`；`CoopDuel` 复用键位、字体。只在房间存续时临时启用后台轮询，离开恢复。上层请勿占用战斗移动和文本输入键。

**玩法**：同一局域网两台机器打开此页。房主填房名，点创建或 Enter，把显示的 IPv4 与端口（默认 27961）告诉队友。队友填房主地址，点加入或 Shift+Enter。双方点准备或 Enter，房主点开始或 Shift+Enter。可在战斗页返回大厅重新准备；退出整个页面会断开双方连接，需要重新组队。

`Runtime/LobbySession.cs` 使用 `L|1|` 消息，经房主确认昵称、席位、准备状态、开战和返回；`D|` 包只在战斗中转交。重名按席位区别。无口令、无自动发现、无掉线续局；仅面向可信局域网的两人练习，不交换角色 ID、装备、存档或奖励。

验证：在工程根目录运行 `pwsh -NoProfile -File .agents/plans/p4/lobby/replay.ps1`，Unity 2022.3.62f3 自带 Mono，真实 TCP 回环 `127.0.0.1` 上两个独立端点。输入校验、重名、准备与取消、房主权限、连续五次开战、双方返回、战中断开和重新组队通过。`LanPeer + LobbySession + BellLink + BellRaid` 模拟输入完成双钟合作，2 次破盾，1865 tick，422 + 438 点伤害，双方结算同步、重试满血及客机返回通过。计时受回环调度影响。另用候选 B 源码、四个组的 Runtime、Unity 成品程序集及上层 `ReloadRoster()` 空壳做编译检查通过。未运行编辑器、Player 或两台实体机器，真人键鼠及实际部署待测。

只写本专包与 `.agents/tmp/p4-lobby/`；token 用量或压缩阈值不可读取，无法精确判断 90%。
