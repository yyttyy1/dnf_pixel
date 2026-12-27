# J26 · 四章按键录放与旧塔救援 · 2026-12-26 上海

开发版 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e` 两组均通过。只读 `.agents/tmp/p4-j26/Project/`，两次录放前后各核五目录 [2,165 项](evidence/source.sha256)，均匹配同级 `candidate.sha256`。每组分别在新进程、新合成档录制和回放；[逐文件比较](evidence/comparison.csv) 无未解释差异。[21 项清单](evidence.sha256) 已回读，摘要 `1f5288e849feb922ec4966664049e8c192f4110071b64340b50665160041e47f`。

- [主线](evidence/full/results.csv)：双职普通 AAA、桥 BBB、钟 ABA，各 16/14/14 战。六路均仅凭起始装、无隐藏，到达 10/20/35/50 级、76,433 XP、36 项必需权益，山门开放。共 [88 首胜](evidence/full/rooms.csv)、24 次首领败退后 R 重试、6 次末房写锁重试、[212 次重读](evidence/full/journey.csv)。[176,543 拍](evidence/full/frames.rle.csv) 与其余六份输出均与 J25 逐字节相同。
- [换位与反制](evidence/full/mechanics.csv)：六路均打断铜轨落锤、回流和汲能；潮印锁定后移出反弹，穿镜墙缺口、站青盘、逆转开核并追击。两职钟路均第 54 拍按 Z 敲铃。召唤首胜共 715 条命令、239 张伙伴命中、26 次合击和 46 次伙伴尾刀；核[事件归属](evidence/full/events.csv)、逐拍损血、重试清契与装备观察器计数。
- [四招](evidence/full/skills.csv)：召唤钟路 14/22/34/44 级装 F/G/H/F，齐驱 197.4，回哨受理，落羽锁点中退后旧目标清空、重进第 38 拍命中 310，镇场替换齐驱。回哨和镇场此处验指令及耗蓝；31→34 跨过 32 级，精确等级边界和辅助效果另验。
- [独立旧塔](evidence/tower/results.csv)：首章交付后六路各回访两次，[重胜不发奖、撞墙救人](evidence/tower/rooms.csv)。写锁期间重复确认不付款，解锁后一次 +80 XP，[1,880→1,960、9→10 项](evidence/tower/ledger.csv)，继续通关无重复奖。重读合计 52 次，确认全街亮灯、救援入口关闭。与 J23 比 [48,975 拍](evidence/tower/frames.rle.csv)、事件、房间及账目完全一致；仅召唤三路 C2 从 `closed` 变为 `offered`。[救援夹具](evidence/tower/Replay.cs) 将旧职业封锁断言改为两职救援前及重读后均有 C2-01。

在 `D:/dnf` 运行：

```powershell
python -B -X utf8 .agents/plans/p4/next/J26/Replay/run.py --pin e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e
```

[入口](run.py) 先核 [J25/J23 归档](evidence/baselines.sha256)，复用 [J25](../../J25/Replay/run.py) `--stage j26 --j25-input` 和 [J23](../../J23/Replay/run.py) 的本地编译与按键流程。加 `--archive` 才写本包证据。Python、.NET 8、Unity 托管引用（默认 `D:/Unity/2022.3.62f3/Editor`，可设 `UNITY_EDITOR_DIR`）。本轮 `.agents/tmp/p4-j26-replay/session-8ti63km1/` 内 `full/run-8i0xb9tw`、`tower/run-lbgqmgu_` 各取 182 个候选源，连表与夹具为 [185](evidence/full/inputs.sha256) / [184](evidence/tower/inputs.sha256) 项；两次编译均仅 M4Game 三个未用字段警告。按键表首末拍均计，展开可核对 [主线](evidence/full/outputs.sha256) 与 [救援](evidence/tower/outputs.sha256) 原始 SHA-256。

战斗用脚本键态替换物理读值，走 `InputRouter → CampaignControls.Frame → Campaign.Tick → BattleSimulation`；镇内选项走 `OpenSite/PickSiteRow`，白石前场走 `Trail.Move/UseTrailStop`。只验离线规则，未启动 Unity 或 Player，未验真人、双机或正式混编。无产品改动，停用本夹具即可回退；候选变更须按新指纹复跑。`master@0ae590c` 未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
