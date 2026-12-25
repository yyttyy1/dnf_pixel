# M5 奖励验收预备 · 仅合成记录

2026-12-25 上海，`D:/dnf`。按[版本计划 §7.3–7.4](../../../../docs/版本详细计划书-v1.md#73-权威与协议边界)预先准备离线样例。**3 局 34 条记录，11 笔有效提交；23 个反例全部在预期步骤以预期原因拒绝。** 本包没有连接协议、网络、Unity 或任何档案，也未实现游戏结算。M5 双端验收尚未开始。

在工程根目录用 Python 3.10+ 标准库复跑，检查器只读同目录三个 JSON：

```powershell
python -B .agents/plans/m5/reward-cases/verify.py
```

实测退出 0，首尾输出如下。正例不符、反例漏报、报错位置或原因不符均退出非零。

```text
PASS 34 records, 3 runs, 11 commits
PASS 23 negative cases rejected at expected step and reason
```

要直接观察失败，在命令末尾追加 [negative.json](negative.json) 的任一案例名。下列两条实测均退出 1：`duplicate-gear` 在 `drop-again` 多出 `gear:red`；`wrong-character` 在 `switched` 错写角色 B。

```powershell
python -B .agents/plans/m5/reward-cases/verify.py duplicate-gear
python -B .agents/plans/m5/reward-cases/verify.py wrong-character
```

## 怎么读

[cases.json](cases.json) 固定每局两名玩家与角色的绑定、房主确认的合成权益和快照字典。[trace.json](trace.json) 记录操作和实际观察值。[verify.py](verify.py) 比较每一步四个栏位的增减与允许发生的变化，连未出战的角色也检查；反例每次只替换正例的一行，互不继承。

- `key` 按 `[RunId, PlayerId, EventId]` 三元组比较；`by` 是提交人。`saved` 四个别名依次指角色 A、B、C、共享池。`memory` 省略表示观察到与 `saved` 相同；`submitted` 是两方发起操作时共同看到的快照，随后依记录顺序核对实际生效结果。`visible` 只描述个人掉落的可见人。
- `fault` 是合成故障条件；`result` 与快照分别检查。物品、装备、经验权益和首胜标记按可重复计数的符号表示，重复标记不会被集合吞掉。`supply` 是合成消耗单位，`team` 是观察栏位，均不定义正式经济、共享池归属或存档字段。

| 记录 | 检查点 |
| --- | --- |
| `run1` | 战败重试零增量；A 勘察已领 XP 后补打只给实战首胜包，B 满包、写失败后凭同号整笔重试。重投、换事件号、重连重发阶段奖均无新增；未确认奖励和代拾拒绝。两人同时拾取仅见本人装备；共用设施房主先提交，客机不重复扣。 |
| `run2` | 旧局迟到无新增；同号阶段奖在新局两人各有一份，首胜不再发。共用设施改为客机先提交，房主不重复扣。 |
| `run3` | 客机席位从 B 改选 C，首胜独立归 C。三局均有回镇和重读，所有栏位保持一致；待重试时禁止提前回镇。 |

依据 [M4 同档联验](../../m4/profile-join/progress.md) 和 [M4 结算](../../m4/settlement/progress.md)：区分近期请求号、角色持久权益和实战首胜，失败不先记已领。M4 的 128 条请求窗口不代表 M5 可直接复用；这里不模拟窗口淘汰或进程崩溃。共享设施按本局同一设施只生效一次，阶段奖可跨局重获，均为本组夹具假设。待 M4-D、M5-A 完成后另验真实并发、丢包重连、双端持久化与单人兼容。

仅写本包，未提交；token 用量或压缩阈值不可读取，无法精确判断 90%，由主会话统一交接。
