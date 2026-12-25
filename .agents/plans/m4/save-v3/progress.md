# M4 存档 v3｜隔离迁移与失败回滚通过

2026-12-25，`D:\dnf`，`master` / `ffbfc53`。按版本计划 §6.3，候选只在 `save-v3/`；不改正式代码、配置、场景、用户档、Editor 档、Git 索引或其他组的包。**唯一新写入版为 `SaveEnvelope.CurrentVersion = 3`**。这是评审差分，正式 M3 仍写 v2。

从工程根目录复验（Python 3、Git 本地历史、Node、PowerShell 7.1+）：

```powershell
python -B .agents/plans/m4/save-v3/verify.py
```

本次退出 0。脚本在包内创建并清理 `run-*`，需要保留副本可加 `--keep`。`git show` 仅取历史源码，`git apply --directory=.../run-*` 仅套到副本；所有合成档及测试进程临时目录均在副本中。

## 差分与接口

- `save-v3.patch`：叠在 `level-cap.patch → slot-adapter.patch` 后。沿用现有 format 和 payload 校验和。`ProfileCodec` 只为 v1/v2 读取 `weapon/top/boots/accessory`，旧饰品经 `EquipmentPreset.Set` 映射至 `necklace`。v3 每预设仅 `id/name` 与 `EquipmentPreset.Slots` 12 个扁平字符串，空槽写空串；字段缺失、双写、重复或悬空引用失败。`EncodeLegacyV0/V1/V2` 仅生成测试夹具。`ProfileStorage.TryRead` 为 v0–2 在目录语义校验前调用 `catalog?.BackfillLegacySlots`，不触发发奖；v0 缺 ID 时跳过已占用的 `migrated_N`。`SaveJson` 精确读 Int64，避免种子/金币经过 double 舍入；已知整数字段只接收整数 token。
- 角色 `GameProfile.DefaultCapacity=24`，`inventoryCapacity` 随克隆和 v3 持久化，最小值 24。旧档首次解码取 `max(24, 旧容量, checked(原实例数 + 22))`，成功写 v3 后直接读定值。实际旧版固定 20、无容量字段，另兼容合成旧档中显式较大值。**不在读档时截断物品**。`ItemInstance.rank` 整数 0–2，旧档缺失默认 0，与 `enhancement` 0–3 分开，具体物品可升哪一阶由工坊表校验。v3 缺容量或阶数字段视作损坏。
- `capacity-bridge.patch`：先套 `capacity/candidate.diff`，再套本差分。将 `ProgressionService.InventoryCapacity` 保留作默认常量，制作、掉落预检、分页标题改读当前档实例容量。`save-v3-tests.patch` 将 M2 测试拷贝改为当前版本，M3 的坏世界夹具显式使用四槽 `EncodeLegacyV2`，避免因槽位错误而误过。
- 旧权益映射与补差复用 `integration/LegacyBridge.cs` 原件；**只在首次进入章节、开放发奖前调用 `LegacyBridge.Prepare`**。v0 `item_000N` 的最大序号仍由该桥恢复，禁止绕过桥直接领新装备。`claim_entry` 使用现有 `world.worldFlags` / `claimedRewards`，`chapter_route` 同样沿用 `choice:Cn-*`、`clear:Cn-*` 和台账键。未知标记和权益保留在已有集合中，不承诺回写任意未知 JSON 结构。可选 `skillLoadout` 由装配包提供；空时省略。

## 实测

| 验证路径 | 结果 |
|---|---|
| 历史源码写合成档 | `b716d4a` M2 的 `EncodeLegacyV0` 和实际 v1 写入器、`855361f` M3 的实际 v2 写入器分别编译，仅改命名空间。v0 是兼容夹具，无独立发布写入器证据。三种读取均不改文件；v1/v2 旧饰品即使少权限标记也能回填再校验。|
| 迁移与权益 | 三版均锁 `.tmp` 注入失败，内存及原文件无变化，重试后 `.bak` 与原始字节相同，再进桥不重复补差。v0 混合缺 ID/已占号无冲突；v1/v2 保留装备、强化、金币、种子、材料、技能、功能、配方、首通、请求号，v2 保留地标、任务、路线、传送、设施、发现、世界奖励与未知标记。|
| 旧档容量 | v0/v1/v2 各用实际 `GrantRoomClear` 和合成保证掉落从 20 → 41 → 42 件，每段重开容量始终 42；第 43 件整笔拒绝、原档不变。新档 24，旧 49 件 → 71，旧显式容量 85 保留。|
| v3 往返 | 等级 90，12 槽穿满、3 预设、阶数 0/1/2、F/G/H 三个技能、章节标记、Int64 极值；克隆、重读和编码字节一致。锁 `.tmp` 再改阶数与发奖，内存、主档、备份均不变。|
| 损坏与未来版 | 15 种坏主档回退时不改原件，显式重存保留 `.rejected-*` 和有效备份；损坏备份也留原件。未来版主或备、未来版只有封套头、双坏或无备份等 6 种情形均拒绝保存与事务提交。`ProgressionM2Tests` 和 `WorldM3Tests` 通过。|

## 合并条件及尚未验证处

1. `verify.py` 复用 `skill-unlock/verify.py` 的等级、技能草案及解锁层，叠槽位包，**只选 `settlement/settlement.patch` 的 `ProfileStorage.cs` 部分**，再接本包、容量和 `skill-loadout`。槽位校验与装配校验都追加在 `ProgressionCatalog.ValidateProgress`，脚本显式保留两项。`settlement` 的保护不可省略：裸 M3 写入器会删除损坏原件。服务路径须用绑定目录的 `ProfileStorage.WithCatalog`；直接裸 `ProfileCodec.Decode` 没有目录回填和语义校验。
2. 当前联编未全套应用 `settlement` 的章节玩法；正式汇合须让 `ResolveDrops` 的批量计数修复只保留一次，`ChapterClaims` 及工坊的满包判断也用 `p.inventoryCapacity`，避免新档默认常量卡住旧档。图纸 / 首通沿用原集合，没有重复写权益字段。若沿用旧测试中的 `SaveEnvelope.Create(ProfileCodec.Encode(p), 2)`，请改 `EncodeLegacyV2`，否则会把 12 槽数据套成 v2。
3. 槽位表来自 `equipment/Slot.csv`，在副本 JSON 注入解锁及每槽一个专用装备定义。已验证结构和真实服务结算，未验证正式导表、物品升阶表、Unity 显示、真人手感或跨进程断电。测试用第三预设由夹具创建，不负责发放第三预设。不要交给旧客户端反向加载新档。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占写入约束仅在本包记录，由主会话统一归档。
