# P103 · J37 护石转换事务 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`，仅隔离合成档预制。P54、P102 实包与 J30 的存档解析器、确定性随机数已一起编译；双职 128 项或组通过，复跑结果逐字一致。正式池与许可数均为 0。只写本包和 `.agents/tmp/p4-prep-p103/`，未提交。

## 复验

工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P103/run.py`，可追加 `--project .agents/tmp/p4-j30/Project` 指定只读副本。Windows、Python 3、.NET 8 SDK，离线 C# 9，警告视作错误。锁 J30 `candidate.sha256` 为 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`，按清单核实际使用的 3 项，连同 P29/P54/P102/本包共 [13 项输入](inputs.sha256)，漂移即停。仅在审核后加 `--write` 刷新本包证据。每次运行使用全新私有目录。

`run-2fwvawnw` 取证，`run-o22o3a9t` 指定副本复跑。输入摘要 `13cbd7a276ca3731f73936cf5bb6c70fe04aa99718effbe59c7caf869fbc6103`，[轨迹](trace.tsv) `54c861657d733e94a9f46356289483a84bba2c8b2768294971f166b9acfdd516`。首次写盘压力测试 40 秒超时，验证脚本时限调至 180 秒，未减用例。

- [Check.cs](Check.cs) 的 `Model` 每职取 P54 合成 23 次有效胜局，关提前出，3 件、5 份。按实例拆解、按三种兼容目标各换一枚；与 `Budget.Apply` 对照原因码、实例、余额与凭据，保底仍 5 份；与同号份数凭据互不干扰。
- `References` 和 `Exclusions` 覆盖当前装备、备用引用、同种另一实例、进退本、余额改变、已拆、改角色/职业、砂溢出、实例冲突、库存满和默认关闭。每职对 J30 物品、P29 装备及效果、旧炉材料和回响片等 113 个标识双向拒绝。P71 第四种摆放样品只供试配。
- `Disk` 经 P102 两个句柄修改备用预设、锁房、回镇。两步各独占一次文件写锁，失败时主备字节、库存和凭据不变；换句柄或重开后原报价成功一次。截断私有合成主档后备份仍识别旧请求；再做 65 轮拆换，每职共 132 笔，重开重投首笔不重发，5 件、0 砂。

## P106 与 J37 接入

P106 已收到接口。取 [Runtime/StoneExchange.cs](Runtime/StoneExchange.cs)、P102 `StoneState/StoneStore/StoneCodec`、P54 `Conversion.cs` 和 J30 `Assets/Campaign/Runtime/Progression/SaveJson.cs` 同编。`Budget.cs` 与 `DeterministicRng.cs` 仅用于对照。`new DnfPixel.P103.StoneExchange(store, samples:true)` 要求 `store` 同时显式启用样品；用 `IsFor(store)` 核对绑定。`PreviewSalvage(instanceId)`、`PreviewRedeem(stoneId)` 可另传稳定 `requestId`，省略则自动分配；展示 `ExchangeQuote.Code/Action/InstanceId/StoneId/SandBefore/SandAfter`。只有 `Ready` 能确认。`Confirm(quote)` 再查身份、版本、锁、当前与全部预设、余额和目标，在 P102 `Transact` 内重算并一次写入库存、砂与 `stone:convert:<请求号>` 凭据。

`ok` 刷新视图；`write_failed` 保留原报价重试；`replay` 只重读结果；同号改目标/操作为 `mismatch`。状态变化优先返回 `equipped/referenced/locked/missing/no_sand`，仍可换但版本不同返回 `stale`，均丢弃旧报价。报价仅内存持有；重启后可用原请求号和原目标重查是否已做，未提交则重新预览确认。测试凭据随合成档保存，无正式联网或待处理队列。

停止引用该包或关闭样品开关即回退。J35 后 J36/G13 及 V15 同版 D1-Check 通过才可交 J37 正式接入；须另取权威许可与角色持档，不能直接沿用 mock 池。未验真人、实体双机、真实断电、正式档、Unity/Player、发布或 P106 最终界面。token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占区阶段交接。
