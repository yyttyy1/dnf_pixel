# P104 · 护石进本预设锁与双席恢复 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`，交龙转 J37。**离线双席回放通过，默认关闭，正式授权 0。** 仅写本包与 `.agents/tmp/p4-prep-p104/`；P102 使用内存合成档。未提交。

## 复验

工程根运行 `python -B -X utf8 .agents/plans/p4/prep/P104/check.py --project .agents/tmp/p4-j30/Project`。项目路径可省略或换同指纹副本，父目录须有 `candidate.sha256`。需 Python 3.10+、.NET 8 SDK 与 G08 使用的本机托管引用。脚本核 J30 清单 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`、实际用到的文件及依赖，冲突即停；仅复制所需材料至新 `replay-*`，G08 Roslyn C# 9 编译运行，默认逐项比对本包证据。审阅新输入后才用 `--write` 更新本包三份证据。

- [231 项输入](inputs.sha256) 摘要 `366732037824b341ce13393dd28c02a4891311b80df3fb5b91a387d77d76aed0`；候选文件按原始字节，包内文本按 LF。P102 冻结三份 `StoneCodec 4be04350 / StoneState 89a6a243 / StoneStore cc9cc29f`。实测曾在 P102 回读校验更改时拦下旧指纹，核对差分后更新。P29 首枚提案与 P55 零授权报告一致。
- [报告](report.json) 与 [逐步双席回放](replay.tsv) 在 `replay-l1a6lyms` 取证、`replay-g4h093u_` 默认比对通过。1,584 项断言（含下述逐帧检查），另有 31 项显式拒绝反例。两次仅见 J30 `M4Game` 三项既有 CS0169。报告 SHA-256 `6374948e04c48221f1685b33488b41a79e3dab71924d4887647be43ea4a648b8`，回放 `9e6f0a18b5753f39dd5063a08dd1b202db6c70ce94db8dea370be9580ebdc32d`。

## 已验

1. [Check.cs](Check.cs) 的 `Store` 通过 P102 同职样品填满两套三槽，跨行共用两件。`SetRoom(true)` 后两行逐格修改、城镇切换与库存交易均拒绝；局内切换不写回。退本原库存、砂、预设、版本保持入场锁定时的值，恢复编辑。零库存空槽、同技能冲突、错职、缺件、错序池、重复席及外部修改已读数组另测。
2. `CompareToTimeline` 对 J30 `Campaign.json`、`SkillTimeline` 实跑 P53 刃风，归一 MP 100，原招和模拟移交各全空、单靶、双靶，0–120 拍共 726 个时点。逐拍比较 MP、技能 CD、绝对顿帧、收招和命中时序。时间单位 Q = 1/3 毫秒，每拍 25 Q；TSV `tick` 是已完成拍数。模拟脱手全中第 56 拍结束（下一输入第 57 拍）可切换，MP 40、技能余冷却 40740 Q、余顿帧 10 Q 保留，未额外扣费。第 76 拍的第三击仍属原施放、原预设和原载体。
3. `Pair` 的 SS 剑剑、SC 剑召、CC 召召各 28 个断点，共 **84 次** JSON 往返恢复。反序发令、同角色名、同目标、重叠出招，恢复分支逐拍走，连续分支按不等间隔走，逐步比较整个帧。每席命中顺序为旧施放 0、1 → 新施放 0 → 旧施放 2，同刻按固定席排序。分别在已完成 56/63 拍切换，3599 拍拒绝，3600 拍可切回，迟到旧输入不补触发。每席冷却独立。
4. `BadInputs` 拒绝同拍切换前旧快照、错局、错席、错人、备用行变化、资源/序号重置、重排/复制命中、缺失待发、旧施放改归新预设、已关闭实例复用。拒绝后原状态不变；离场清未到事件，新局空历史。召唤师仅用合成手令，追击亦为夹具，未假定新招或召唤段可授权。

## 接入与回退

- [Runtime/BattleLock.cs](Runtime/BattleLock.cs) 同编 P71 `StoneDesk`、P54 `Conversion`、P102 三份与 J30 `Progression/SaveJson.cs`，无 UI 或 P53 强依赖。用本局持有者成功调用 `store.SetRoom(true)` 后的 `Read()`，`BattleLock.Open(runId, first, second, samples:true)` 固定游戏席 0/1，可省第二席。战中 `TrySwitch(seat, preset, sequence)` 按席单调递增；拒绝也消费输入序号。`Advance(ticks)` 由同一 120 Hz 规则时钟驱动。P106 `StoneWorkshop` 已对齐 `Active/Remaining/TrySwitch` 与 `StonePanel.BindBattle`；其 UI 编译验收归 P106。
- `Cast` 为程序集内**合成轨迹**输入，预先从 P53 取得命中列表，不接实际伤害与碰撞。`Capture()` 记录已锁定两行、角色与版本、MP、动作及技能余量、切换余拍、末输入序号、待发和已命中凭据。`battle = battle.Resume(frame)` 要求仍有本机权威实例逐项复核，成功才关闭旧写者，不重复发送命中。不是脱离主机的冷启动存档，也不是网络快照格式；完整历史仅用于短局对照。
- 回退调用 `Close()` 丢弃局内轨迹，持锁方 `SetRoom(false)` 后释放；停用试验入口即可，无正式工程差分。未改技能、许可、产出或结算，未验证网络、断线补领、Unity、Player、实体双机、真人及发布。仍等 J35 后 J36/G13、V15 同版 D1-Check 再到 J37，正式接线须由权威战斗提供事件与状态。

token 用量或压缩阈值不可读取，无法精确判断 90%。按本次独占边界只在本包保存阶段记录。
