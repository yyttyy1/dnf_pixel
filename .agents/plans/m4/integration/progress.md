# M4 隔离联调｜新档通过，旧档需迁移

2026-12-25，`D:\dnf`，`master`。等级补丁、领奖样机和首章台账已联编通过；原样组合在旧档首次领取时有两类问题，`LegacyBridge.cs` 候选修正通过。全部修改和合成档仅在本目录；未改正式代码、配置、其他工作组文件，未接触玩家或 Editor 档，未提交 Git。

## 复验

工程根目录下运行（Git、Python 3、Node、PowerShell 7.1+，正式源码仍是补丁前版本）：

```powershell
pwsh -NoProfile -File .agents/plans/m4/integration/Run-Integration.ps1
```

本次返回 0，完整输出见本机 `results.txt`，`Isolated tree:` 为 `integration/run-5tln3_wn`。脚本将两个上游测试入口及其依赖原样复制到这里，再执行 `python -B verify.py --keep` 和 `pwsh -NoProfile -File Run-ClaimTests.ps1 -PatchedRoot <副本>`。直接读取 `../chapter-encounters/` 台账与路线表；等级验证器读取 `../progression/` 数值草案。实际用 90 级导出，排除 `M3TestAdapter.cs`。复用已有镜像、只重跑本组旧档和战斗测试：

```powershell
pwsh -NoProfile -File .agents/plans/m4/integration/Run-Integration.ps1 -PatchedRoot .agents/plans/m4/integration/run-5tln3_wn -OnlyExtra
```

`BASELINE` 表示在未加修正的副本上复现缺陷，`PASS` 表示断言通过。若上游已修复，应复核该断言和补偿策略，不能再套第二层补偿。上游版本 SHA-256 前 12 位：`level-cap.patch` 97DDB335D03F、`ChapterClaims.cs` 0D5D2691DCAB、经验台账 125D50F85F44、路线表 35F3031D69B1。

## 实测结果

| 用例 | 结果 |
|---|---|
| M2、M3、等级与导表夹具 | 全通过。Lv.1→10 累计 1880，Lv.10→11 需 500；旧 v0/v1/v2 测试档可跨级保存和重载。 |
| `Run-ClaimTests.ps1` | 标准、修桥、修钟各无/有救援：出发 1180、首领 1460、结章 1880，隐藏另 80；Lv.10 余 0/80。两捷径 32 种已领子集、切线、回头补打、满包、勘察/救援/首领写失败、同号重试、并发和缓存淘汰均通过。 |
| `IntegrationTests.cs` 真实战斗信号 | 六条路径用 120 Hz `BattleSimulation`、真实角色构筑及 AI 结算，`RoomCleared` 和 `WallStunned(gate_wall_charge)` 来自战斗事件队列。钟路成功响铃一次。全路重载为 1880 或 1960 XP；标准 4 场，桥钟各 2 场。 |
| v0 基线 → 候选 | 既有 `item_0001` 但缺序号，首次领装备返回 `SaveFailed: Duplicate item instance`。候选恢复最大序号后生成 `item_0002`，原装备保留。 |
| v1/v2 三层已领基线 → 候选 | 原样重新打 C1-01 仍领 60 XP、绳、装备。候选从 270 XP 只补 190，v2 已救援另补 80；继续新委托和 C1-03 后分别 1880/1960，保留旧键、请求号与通关数。三版均锁 `.tmp` 验写失败回滚、重载重试与 `.bak` 保留。 |
| v2 已修桥、旧 `floor:1` + `floor:3` | 旧 180 只补 160，不猜已打第二层。巡山、勘察 690、出发、结章后 1880，保持 2 场、已耗绳和修桥状态。 |

## 候选接入与边界

`LegacyBridge.Prepare` 建议在首次正式进入章节、开放领取前调用，失败则不开放领奖，重试仍按旧档处理。用 `TryCommitAtomic` 一次提交序号、旧首通映射、XP 差额和奖励键。旧 `floor:1/2/3` 分别对应 C1-01/02/04，已付 60/90/120，补差 0/30/160；旧世界已发现点灯人而缺隐藏 XP 键才补 80。已有新键不重发。该方案假定旧楼层和新章节不再并行发奖；正式采用前需确认历史版本奖励数值，无法从 v0 缺失的领取记录推断历史首通。不回补无证据的装备、材料或剧情。v0 编号修复可下沉至解码器，避免其他入口也遇到编号冲突。

本组只验证规则与存储。测试程序根据章节顺序连接战斗与领奖服务；现有核心没有独立 C1-03，测试在内存中把一只巡山偶与一只抛石偶组合为该房。物品为固定夹具；标准线撞墙按 M4 规则直接交领奖服务，未改 M3 `AdventureSession`。未验证 Unity 场景、完整 UI、正式掉落或真人手感。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占写入约束，由主会话统一归档。
