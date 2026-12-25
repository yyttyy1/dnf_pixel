# M5 双人合作离线验收向量

2026-12-25 上海 · 已交付夹具和期望检查器。依据[版本详细计划书 §7.2–7.4](../../../../docs/版本详细计划书-v1.md)，为未来双端验证预备。**当前仅验证数据比对，不代表联机、丢包实测或 M5 验收通过。**

从 `D:/dnf` 用 Node 运行，无外部依赖，不生成文件：

```powershell
node .agents/plans/m5/offline-cases/check.mjs --self-test
node .agents/plans/m5/offline-cases/check.mjs .agents/plans/m5/offline-cases/pass.jsonl
node .agents/plans/m5/offline-cases/check.mjs --case guest-menu .agents/plans/m5/offline-cases/menu-wrong.jsonl
```

实跑 Node v24.16.0：前两条退出 0，8 组共 25 个检查点；自检拒绝 [34 个行为反例](negative.json) 和 10 个格式或完整性反例。第三条故意将客机菜单设为全队暂停，预期且实得退出 1，报 `guest-menu/local.paused 期望 false，收到 true`。行为反例每次仅替换正样本中的一个字段，按 `[用例, 检查点, 字段, 错误值]` 定位，并断言失败位置。

| 用例 ID | 操作及观察重点 |
| --- | --- |
| `commands` | 人内乱序、重复和迟到；同号异人分别消费；伤害及冷却只认房主 |
| `correction` | 客机预测回滚、旧位置不覆盖新样本、丢失后补齐必杀、重复通知只确认一次 |
| `reconnect` | 客机离线时主队继续，回原席与当前阶段，超期释放，已关局可返回 |
| `host-exit` | 设置中收到离场结果，错误页可返回，旧消息不能污染同名新房 |
| `guest-menu` | 客机设置不暂停主队、不同步偏好，关闭后不串键、不吞新输入 |
| `team-pause` | 重复确认、否决后重开、全票暂停与恢复、暂停中房主失联 |
| `contribution` | 打断、破盾、解场、资源支援、阶段推进按参与人核对，零伤害也计，重传不重计 |
| `retry` | 双端失败结果一致，可重试，旧阶段、输入及失败页不会覆盖新尝试 |

## 如何接入观测

1. 逐组独立执行 [vectors.json](vectors.json) 的 `given` 前置与各 `drive` 操作。`expect` 只给检查器；采集方按实际行为生成观测，不从期望回填。H 是房主，G 是客机；ID 是单次用例的稳定标签，不依赖显示名。指令使用 [InputActionCatalog](../../../../Assets/Scripts/Input/InputActionCatalog.cs) 的动作标识。
2. 每个检查点写一行 UTF-8 JSON，格式参考 [pass.jsonl](pass.jsonl)：`["team-pause","single",{"paused":false,"hostAdvanced":true}]`。本地采样建议放 `.agents/tmp/m5-offline-cases/`。把第二条命令最后的文件替换成整批观测；单组改用第三条的 `--case ID`，文件只含该组。
3. 每组内按步骤顺序，组间可交错。字段名、类型、数量、数组顺序和重复次数严格匹配；不允许未定义字段，空行忽略。名单按 H、G 排列，贡献按事件编号排列，输入保持实际消费顺序。采集方不得先去重。`hostAdvanced` 比较采样区间开始与结束的权威规则进度；`guestMatchesHost` 对照两端完整贡献归属与明细。缺失证据保留缺项，检查应失败。

## 后续边界

位置、席位、尝试和阶段标签、保留期结束、丢弃或延迟某次样本均为指定测试条件。返回房间列表是此夹具选用的恢复路径。未约定正式包结构、重传策略、超时值、投票交互、贡献权重或房主迁移。奖励与共享消耗由另一组验收。

只新增本目录文件，`master` 基线 `ffbfc53`，未提交。未接网络栈、战斗或存档。M4 退出、存档边界冻结且 M5-A 汇合后，再由联机组采集双端记录；仍需两台机器验证标准延迟和人为丢包下完整首领、掉线恢复、单人流程及旧档回归。token 用量或压缩阈值不可读取，无法精确判断 90%。
