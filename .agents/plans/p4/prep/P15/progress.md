# P15 · 终局个人领取与共享交付（2026-12-26，上海）

J23 隔离合编完成，供 P19 联调。**60 项通过**，记录见 [逐项结果](evidence/checks.tsv)、[运行输出](evidence/result.txt)。原 M5 样例另经原校验器跑过 34 条记录、3 局、11 笔提交和 23 个应拒反例。P15 从该样例读取 A/B、A/B、A/C 三局绑定并实写 v6 合成档；样例的阶段碎片、掉落和虚拟公池不进入正式终局。此处不是 J29/G11 同版验收。

## 接入和边界

1. 仅将 [Runtime](Runtime/) 下三个 `.cs` 一起合编进 `Assets/Campaign/Runtime/` 的原战役程序集（依赖 `ProgressionService.TryCommitAtomic`、`CampaignTables.Rules` 内部成员）。不改 v6 字段或表，不引入新奖励池。J26 同版核实 `TrialGate.CompletionFlag`、名册路径、山门四条件和 `WorldService.Repair` 后由 J29 接入，J30 合流，G11 重跑。`Verify/` 和合成档不进运行包。
2. P14 确认版本、身份，P17 确认出战席位，P13 房主裁定正式胜利。`ExpeditionOwner(playerId, characterId)` 只取稳定身份与锁定的名册 `default` 或小写 N 格 GUID，不取名字和座位号。每个本地名册根对应唯一稳定玩家；角色服务由该玩家当前名册提供，不能用另一名册同名 `default` 服务。P15 检查服务保存路径的角色号；网络身份、名册根和可信房主快照由接入层绑定。局号、玩家号均非空、UTF-8 最多 128 字节。正式重开新局号，失败重试前不发凭据。
3. 在房主独立持久目录创建 `new ExpeditionLedger(dir)`，以同一目录恢复。只有规则层能调用 `RecordVictory(runId, practice, cleared, seats)`；练习、败退、非法队伍、冲突角色返回 false。正式胜利写失败时留在待结算页，重试原局原席。全队同一 `.win` 先落 `.tmp`，flush、回读验证、同目录改名后才可取 `Pending(runId, owner)`；个人仅接收自己的字符串，最长 460 ASCII 字节。该串含 `RunId + PlayerId + TrialGate.CompletionFlag`、角色绑定、一次生成的句柄。重读同局返回原串，换席不重签。每笔确认独立 `.ack`，没有 128 笔淘汰。
4. 单人和同进程复验调用见下。正式双端以 P14 已接受的房主快照中该席原串逐字匹配作为 `confirms`，不接受客机上报的胜利布尔值或自行构造的凭据。凭据校验和用于检测文件损坏，不是网络身份校验。确认返回房主后才按发送席调用 `Acknowledge`；返回 false 保留重试。重启用 `Undelivered(owner)` 恢复该角色跨局待确认原串。读异常 `InvalidDataException`、`IOException`、`UnauthorizedAccessException` 保留原件并提示重试；不据返镇动作推断胜利。未完成个人写入时禁止换角或传送，未收到回执不删除房主待办。

```csharp
var ledger = new ExpeditionLedger(dir);
if (ledger.RecordVictory(runId, practice, cleared, seats))
{
    string ticket = ledger.Pending(runId, owner);
    if (ticket != null)
    {
        var result = ExpeditionPayout.Claim(service, owner, ticket, ledger.Confirms);
        if (result == ExpeditionClaim.FirstWin || result == ExpeditionClaim.AlreadyCompleted)
            ledger.Acknowledge(owner, ticket); // 真实传输：由房主收到该席 ACK 后执行
    }
}
```

`Claim` 只在当前主档与服务一致时处理。首次在 `world.claimedWorldRewards` 记录个人三元组，在 `world.worldFlags` 记录原 `ending:ENDGAME_TRIAL`；同一事务提交后才显示首胜、回镇交班。角色已有原结局标记（含离线单通）只回执，跨局不重写个人档；不会读取旧构筑覆盖新预设。`Retry` 等写锁解除、恢复原档或重载当前服务再尝试，`Rejected` 核对来源、角色和入场四项。不得对这两种结果回执。`FirstWin` 只表示本次实际新写，补遗和重读沿用 J15。

共享请求独立于团本通关，**不把修复设为远征门槛**。由房主选定发起世界及其唯一服务 `new ExpeditionDelivery(worldService, worldOwner, practice, seats)`，只在该世界的原交互确认页调用 `Submit(sender, WorldId, "bridge" 或 "clock")`。两人发往同一世界，原 `WorldService.Repair` 原子扣一根铜丝绳并记录地标；世界 ID 取玩家与角色，事件 ID 取目标地标。即使近期请求号淘汰，原 `landmarkChoice` 仍阻止二次扣除。`WorldCode.Ok` 才计新交付，`DuplicateRequest` 为同一目标已交付，`ChoiceLocked` 为另一分支已选，`SaveFailed` 同世界同事件重试。客机世界由该世界持档端应用房主确认，房主不得代写远端玩家档；本包仅验服务边界。

## 复验和撤回

在 `D:/dnf` 运行 `python -B -X utf8 .agents/plans/p4/prep/P15/Verify/run.py`。复用 G08 离线 .NET 8 编译驱动及本机原有程序集引用，不启动 Unity、Player 或网络。每次新建 `.agents/tmp/p4-prep-p15/run-*`。本次 `run-baf8inni`，3 个 J23 `M4Game.cs` 既有未用字段警告，退出 0；原件前后指纹一致。`ExpeditionFixture.Open(config, isolatedRoot, owner, classId, profile = null)` 可克隆 P16 外部合成档；`Reload` 要求现有有效主档。每个模拟玩家独立根。

- 锁版 J23 `candidate.sha256`：`0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。仅拷取校验后的 C# 与 Campaign.json，未改候选。含 G08、M5 和本包的 [178 项输入](evidence/inputs.sha256) SHA-256 `174a9a79199b477500293ed737eb17fdde450e3dbc74e81003259c0c8da9751a`，[包内证据清单](evidence.sha256) SHA-256 `7235c180e027fd6b9103dc301d3a80686a6cba9fa0c9d6203ced48dc84d8904e`。
- 实测：双职 Lv50，四项缺一逐项拒绝；写未确认、未写即断、重开、换角、预设变化、同档并发、两种地标并发与淘汰后重放；主机战果锁、回执锁、角色档锁、旧服务和损坏旁档。通过重新打开存储及服务模拟恢复，未测整机断电、真实丢包、实体双机、真人和最终 J26/P19 接线。J23 的召唤师仍为隔离席，非整程通关证明。
- 回退：撤去三文件及使用者接线，保留测试前独立名册、v6 档及对应旁账副本；不要清空待确认目录后重建同局。开发阶段只动本包与个人临时目录，无玩家档需回退。`master@0ae590c`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界在此记录，由龙统一交接。
