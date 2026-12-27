# P87 · 双影馆战后回看 · V15-Trace 预制

2026-12-26 上海，D:/dnf，master。交 P85，经 P86 入口联测。仅写本包和 `.agents/tmp/p4-prep-p87/`，未提交。正式 V15 仍需 V14 后各包同版合流验收。

**玩法**：单人完整演武、三项分练及双人胜败均可从结果页按普攻打开；左右翻拍、上下快退/快进 120 个采样、追斩/破势跳前后事件、交互播停、回风守切换 ¼ 速、跳跃切席、暂停退回原结果页。沿用改键；鼠标可拖动、点按面板。切席停在同一拍。打开后屏蔽重新挑战、返镇和领取；单人先处理待保存。退出、离场、重试和换局解绑。回看不读写角色档或发凭据，不复发战斗音；只有主动面板操作驱动 P69 提示音。

**接入**：P85 已在 `combined` 中调用。顺序 P80 → P88.common(15) → P85.install_mirror（P48/P64）→ P85.install_review（P50/P69）→ P86.apply（P49）→ [wire.py](wire.py) 的 `apply(project)` → P85.dojo。可对上述 P86 后尚未装 P87 的私有副本执行 `python -B .agents/plans/p4/prep/P87/wire.py <Project>`；沿用 P85.private / transact 的目录、冻结、重定向、硬链、冲突校验，先在临时副本核对全部锚点。共 12 路径，见 [9 个 C# 文件](changes.sha256) 及 3 个新增 .meta。撤回用安装前副本重新组装；整版失败退 V14。

- [HallTrace](Runtime/HallTrace.cs) 给 P50 的 `TraceRecorder.Hall`、`TraceFrame` 增加镜房只读输入，用 P50 `ReviewTrack` 和 `ReviewPanel` 管理两席。单人取实际 `MirrorRun.Step` 的输入与结果，双人取房主经过固定席准入处理的两路输入与发布帧。P48 没有职业技能、MP 或伙伴施法；不为镜房伪造技能段或覆盖许可。原职业 `SkillTimeline` 和 `SummonEvent` 仍由 P50 观察。
- [MirrorHistory](Runtime/MirrorHistory.cs) 仅在 P49 附带最近 64 拍的 `MirrorPacket.Trace`，补每六拍发包和短断错过的画面；同一席、局、尝试和拍号只采一次。旧协议或异常历史降为已接收的权威快照，缺失输入标明未收录。每局最多保留末 14,400 拍；若长断或截断，面板提示缺拍总数，显示真实原始拍号。离队后仍沿用固定席。
- [HallReviewHud](Runtime/HallReviewHud.cs) 复用 P48 场景、角色、脚点、预警与结果页双席外观。双人 `MirrorPairPanel.Observe` 接有效视图，在结果动作前调 `ReviewStep(Down,seconds)`，先画 `DrawReview(first,second)`。保留 P69 实时声音去重；切席先解绑，避免额外打开/关闭声。双人正式开关仍由 P86 默认关闭。

**复验**：根执行 `python -B -X utf8 .agents/plans/p4/prep/P87/check.py`。校验 J30 `ca5f03dd…a765c` 与其 P80 派生清单 `db4641b2…d24f0`，按需读取 `.agents/tmp/p4-prep-p80/build-ad63cws_/Project`，不复制整工程。[输入](inputs.sha256) · [逐轨实测](review.csv) · [证据](evidence.sha256) SHA-256 `4d1f20bf92a14760a24b2b065ed7cc3cfcd0df80ab571fceee77700e61b89407`。

两次独立离线 C# 9 编译 275 源、.NET 驱动 282 源，通过 P87 304,953 / 304,931 次断言，均 156 轨、最大镜房快照 4,988 字节（上限 11,000）。P50 原套件另计 16 例、1,537 对照拍、145 事件、6,267 断言，`events.csv`、`results.csv` 逐字节一致。重复安装拒绝且不改变副本。

P49 本机 TCP 双剑/剑召/双召 × 交换房主 × 常态、120 ms、抖动、短断重连、反复进出共 30 组；每端每拍与房主及用采纳输入重放的独立战斗比较，156 轨零缺拍，无重响、凭据提交或角色状态漂移。真实回环各轮延时可变，复验跨轮核对同局席序、胜败、缺拍、开关声音、全队命中，不要求抖动时两次终局拍号相等。另测长断缺 70 拍（第 10 拍直达第 81 拍）、坏窗口、旧房、离队续战、原角色恢复、失败重试、同拍重复快照及销毁后旧面板。未跑 Unity/Player、设备实听、实体双机、真人操作或发布；P85 负责合流入口及完整 UI 操作验证。

token 用量或压缩阈值不可读取，无法精确判断 90%。
