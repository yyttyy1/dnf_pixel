# P102 · 角色护石库存、三槽与预设（J37 隔离预制）

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。只写本包与 `.agents/tmp/p4-prep-p102/`，未提交。独占区内以本页交接。token 用量或压缩阈值不可读取，无法精确判断 90%。

## 复验

工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P102/run.py`，可加 `--project .agents/tmp/p4-j30/Project` 或显式指定同指纹副本。脚本先核 J30 父清单 `ca5f03dd…765c` 及所需文件、P54/P71/P89 与本包源码，差异即停；独立新目录离线编译 C# 9，警告视为错误，不写候选。`--write` 仅包维护者审核变更后重录证据用。[输入指纹](inputs.sha256) SHA-256 `2230c4208af49d216ab5ebc5208f96a223fa2fc4c14787c706c736c7a1804604`；[两进程轨迹](trace.tsv) SHA-256 `1eb2bdc8175c0d8e72a5fbbe8f23020be71d636eaa6fdb57f3dfc35774c671fa`。`run-n8gcst5c` 录制，指定副本 `run-f8uuayrz` 复验一致。

[Check.cs](Check.cs) 首进程 367 项、冷启动 25 项。P89 的 V11、V12、V13、V14、V15、Jump15 六份合成档，双职共 12 次首次迁入，重复开档，再逆序换角跨进程重读。30 个输入文件前后字节一致。均从零砂、零库存、零份数、空收据、两组各三空槽起步，旧首胜不追认。追加旧档未知字段不丢失，错职业、远征首胜归属错、过新版、名册校验失败拒绝。P71 实例、装卸与互斥逐项对照；越界、重复、同技能、悬空引用、越职、篡改身份、清旧凭据、外部引用泄漏均被阻止。三处排他写锁及替换拒绝不改内存和文件，解锁重提仅一次；同版本两写者竞争只提交一笔；跨句柄锁场、退场与释放句柄可恢复。主备各五组未知字段/版本/身份反例，单损恢复保留收据、双损停写。以上为合成输入，非正式发奖或真实断电测试。

## 接入与回退

在个人副本同程序集编入 [StoneState](Runtime/StoneState.cs)、[StoneCodec](Runtime/StoneCodec.cs)、[StoneStore](Runtime/StoneStore.cs)、`P54/Runtime/Conversion.cs` 和 J30 的 `Assets/Campaign/Runtime/Progression/SaveJson.cs`（整数为 long）。[StoneMigration](Runtime/StoneMigration.cs) 仅迁入夹具需要。已通知 P103/104/106；P103 回报转换联编通过。未改正式工程、授权表、掉落池、技能段或真实存档。

- `DnfPixel.P102.StoneStore(player, character, job, samples:false, directory:null)` 默认池空、无目录访问。仅合成实验显式开 `samples:true` 后可存取，目录省略则内存模式；`SeedSamples(sand:1)` 只在版本零注入与 P71 相同的五实例。池第四种仅为填满第三槽的展示件，P103 转换只取 P54 兼容三种。石种与 `SkillOf` 均为假数据，不构成授权。
- `StoneMigration.FromLegacy(rosterText, character, player, profileText, samples:true, directory:...)` 接上游名册及档案验收后的只读文本：名册 v2 `slots[].id`（实际行第 0 项）、该席 `expedition.id`、该席 v6 `save.json`。`default` 用根角色，其他用 `Characters/<id>/`。校验职业及已有远征归属；不依赖显示名，不读写路径，不回写旧档。旧档无稳定远征 ID 时须交回上游建立身份，本包不会猜测。未重做 P89 的整树校验和恢复门。
- `Read()` 深拷贝，`Inventory` 是 P54 的 `Stone[]`，`Presets[2][3]` 按实例 ID、空为 null；`Equipped` 当前行，`Referenced` 全部六格。`TrySet(preset,slot,expected,next)` 零基位置及预期实例，`TrySwitch(preset)` 仅镇内。`SetRoom(true)` 提升版本、封两组及库存，战斗切换只在 P104 副本，结束 `SetRoom(false)` 或释放句柄。句柄间锁只适用于相同磁盘目录和角色；纯内存用同一实例。
- `Transact(expectedRevision, change)` 只给受信本地逻辑。持写锁重读主备，校验版本后传入候选副本；回调返回 `ok`、结构合法、旧收据未被改删才提交整份，其他码原样返回。`Receipts`、`Sand`、`Inventory`、`Progress` 同次提交；业务幂等由 P103 重核请求号和内容。`LockPath` 可持 `FileShare.None` 复现 `write_failed`；此时 `Read` 可能仍是上次快照，不可据此判定落盘成功。`stale` 须重新预览。
- 磁盘文件 `p102-<归属摘要>.samples.json` 与 `.bak` 只放指定合成目录；临时文件刷盘、校验、原子替换主档后刷新同版本镜像。`Status=current` 表示两份同版，`recovered` 取用镜像，下次成功提交保留损坏主档 `.rejected`；版本、未知字段、错属或双损停写。主档替换是提交点，若其后镜像更新失败，报告 `single_copy`，不能当作双份落盘确认；镜像刷新前断电又损主档可能丢失末笔，正式 ACK 仍须做同版双份核验。未做实体双机、Unity/Player、真人或正式候选验收。

回退：释放句柄，弃掉预制工作副本与独立样品目录，从原始未变更版本重新组装。正式仍须 J35 → J36/G13、V15 同版 D1-Check 后才到 J37，接入前补验真实角色迁档、正式许可、同步锁定及断线结算，本包不签收这些门槛。
