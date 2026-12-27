# 03 · 抹平者 · 双钟回响

2026-12-26，`D:/dnf`。双人合作练习，不写角色档，不发奖励。主会话合入 `Runtime/*.cs` 与 `Resources/P4/duel/*.png`（Point、无压缩），与 lobby 同程序集。已由大厅组接 `new DnfPixel.Adventure.CoopDuel(host, send, keys, font)`；每 Update 调 `Tick(float unscaledDeltaTime)`，传入整条 `Receive("D|…")`，900×450 组内 `Draw(Rect)`，`ExitRequested` 交大厅同步返回；离开时丢弃实例。

90 秒内，两人分站西钟和东钟 1 秒破盾，靠近核心从左右夹击，8 秒后重新站台。默认方向键移动，按住 X 连斩、S 破势，红带锁定后 C 起跳、D 格挡或离开横排，靠近倒下队友按住 Z 1 秒救援。使用各自本机改键。结算显示伤害、救援和共同破盾；双方按 R 或点再战后开新局。

`BellRaid` 由房主按 120 Hz 推进；客机只发带局号和序号的九位按键掩码（`D|I`），房主以约 20 Hz 发状态（`D|S`），结算后 `D|R` 请求重试。连续 400 ms 无输入则松开，不用旧局数据。网络连接与离场由 lobby 和 lan 管理。

`python -B .agents/plans/p4/duel/pack.py` 从项目原创 S2 钟楼、H11 剑士、E3 二阶段守门人重配色剪辑生成战场和 8×4 动作图。每格 128×96，依次行走、横斩、破势、首领（前 6 待机、后 2 破防）。[背景与人物试摆](preview.png) 已检查，非实机截图。首领借用守门人外壳，独立终局形象仍可替换。

`pwsh -NoProfile -File .agents/plans/p4/duel/check.ps1` 通过：Unity 2022.3.62f3 随附编译器引用 M4 成品 DLL 编译三份运行源码；Mono 回放验证分站、超时、救援中断、跳跃/撤离/格挡、异常与重复命令、延迟批次、失联松键、同步胜败与两次投票重试。lobby 组另报本机 TCP 回环两次破盾、击杀并重试通过。未做跨机实测、Unity Player 人手试玩、断线重连或正式团本奖励。该战场为独立标准化练习规则，未接 M4 角色构筑。

token 用量或压缩阈值不可读取，无法精确判断 90%。本文件为独占目录交接。
