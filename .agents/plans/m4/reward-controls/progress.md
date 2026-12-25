# 受阻奖励操作 · 2026-12-25

`D:\dnf`，`master` / `ffbfc53`。仅本目录隔离副本；不改正式工程、用户档、其他组目录或索引，未提交。主会话可审 `reward-controls.patch`（SHA-256 前 12 位 `A8158FAFF2DB`），已向 U3/U4 同步交互与证据。未做美术或启动 Unity。

**复现**：真实 `AdventureSession`、`ProgressionService`、`BattleSimulation`、`InputRouter`、M2/M3 Game 的 `Update` 与 HUD 的 `OnGUI`，搭配内存 `IProfileStore`、模拟键盘边界与 GUI 点击。第一房真实普攻击杀，注入存储异常。路径和坐标为 HUD 的 1280×720 左上原点。

| 原版 | 实证 |
|---|---|
| M2 `M2AdventureHud.cs:271` | `重试本次结算` 与 `只重练当前房` 都是 `(430,382,190,42)`，先画结算后画重练。模拟同点分别选第一、第二回调：前者重试失败仍冻结，后者直接切回 Fighting 并丢掉请求。不能凭绘制顺序断言 Unity 真机必定触发哪一个，未发现“一次点击必调两次”的证据。 |
| M3 `M3TownHud.cs:395` | 重练 `(424,384,210,44)` 和结算 `(424,438,210,44)` 相隔 10 px，没有坐标重叠。受阻显示“战斗暂停”，点重练回调会丢请求。 |
| 键盘（两版） | 受阻时 R 先走 `RetryCurrentRoom → AdventureSession.RetryRoom`，阶段从 RoomCleared 变 Fighting，未重试存储，旧请求失效。损失的是当次结算机会；并非永久丧失首通资格。 |
| 回镇（两版） | 存储恢复后点击上方回镇，`Active=false` 但 `RewardBlocked=true`，随后直接调用旧 `Session.RetryReward` 仍可补领奖励。这是会话 API 实证，不代表镇上存在可点击的补领按钮。 |

**候选**：改两个 Game、两个 HUD、`AdventureSession`，新增共用 `RewardControls.cs` 和 `.meta`。受阻独占面板，重试用当前 `Retry` 绑定，同帧键鼠只接受一次；只保留明确的“放弃本次奖励并回镇”，无顶栏快捷回镇、无普通重练或误导页脚。键位设置打开则底层 HUD 不出控件。普通战败仍可重练。`RetryRoom()` 拒绝清待结算，离开成功才清理；旧 M2/M3 仍经 `SaveNow`，若持续失败，需恢复写盘后才能回镇。未新增背包整理、跨退出保存待结算或另一套发奖逻辑。

**实测**：两版均通过写失败、同帧 R + 重试 + 放弃仅尝试一笔、释放后不自动重试、恢复后鼠标/键盘分测原 ID 各一笔、下一层及回镇、满 20 格拒领、回镇失败保留、放弃成功旧请求不可再领、AI 实际击败后重练、右 Shift 改键、设置覆盖、5 组尺寸。具体命令、判断与边界见 [复验说明](recheck.md)。仅共享文件补丁顺序兼容性通过，不等同章节全包联编。token 用量或压缩阈值不可读取，无法精确判断 90%。
