# 2026-12-25 多会话工作总归档

本目录是 dnf_pixel 在 2026-12-25 上海时间由主会话与并行子会话产出的候选、方案、验证与制作记录的永久入口。归档时间为 23:45，工作区为 `D:/dnf`，分支 `master`。

## 快速入口

- 当前总进度与各轮结论：[WORK.md](../WORK.md)
- 长期约定：[MEMORY.md](../memory/MEMORY.md)
- 派单、独占范围、依赖与后续任务：[dispatch.md](../plans/dispatch.md)
- 用户选稿入口：[selections/README.md](../plans/selections/README.md) 与 [review-next.html](../plans/review-next.html)
- 各阶段交接：[handoffs/](../handoffs/)
- 版本计划与并行提示词：[版本详细计划书-v1.md](../../docs/版本详细计划书-v1.md)、[并行任务提示词-v1.md](../../docs/并行任务提示词-v1.md)、[M4并行任务与提示词-v1.md](../../docs/M4并行任务与提示词-v1.md)

## 已归档的工作内容

- 主角与动作：`.agents/art/swordsman/2026-12-25/`，包含模型、横斩、走跑、跳跃、受击、技能姿态、换装、像素稿、审图与逐包验证记录。
- 暮铃镇重制：`.agents/art/maps/dusk-town-rework-v1/`，包含概念稿、A 方案分层、地表、街区、地标、状态、相机、组装与隔离 Unity 验收。
- 战斗美术与界面：`.agents/art/production-v1/`，包含场景、敌人、英雄试摆、F1–F8 特效、U1–U5、物品 I1/I2、结算 F4、NPC 与怪物技能特效候选。
- M4 养成、章节与试玩：`.agents/plans/m4/`，包含成长、技能、装备、章节、存档、工坊、结算、回放、数值、声音、设置、GM 与多轮隔离试玩交付。
- M5 离线联调、剑技候选、V1/V2 方案与多轮验收：`.agents/plans/m5/`、`.agents/plans/sword-soul-skill-options-20261225/`、`.agents/plans/v1/`、`.agents/plans/v2/` 等目录。
- 设计、制作与并行契约：[docs/](../../docs/)。

## 归档边界

本归档保存各会话可复查的方案、源码、样稿、数据、验证和交接，不把候选稿自动提升为正式游戏资产。正式 Unity 工程、场景、配置与用户档仍由主会话另行接入和验收。

按 [HANDOFF.md](../HANDOFF.md)，`.agents/tmp/` 与 `.agents/backups/` 继续只留本机，不进入 Git；原始参考视频、临时截图、Unity 构建目录和本机运行日志也不入库。对应结果、来源、验证结论与恢复路径保存在上述永久记录中。

## 提交前审计

- Git 未跟踪工作成果共 13,427 个文件、605.49 MiB；其中没有单文件达到 100 MiB，也没有超过 25 MiB 的文件。
- 396 个未跟踪 JSON 文件全部可解析；配置导表 `--check`、剑技 cue 离线检查和 `git diff --check` 通过。
- 文件名与文本内容密钥扫描未发现凭据或私钥。
- `.gitattributes` 继续把 `.agents/art/**` 设为逐字节保存，避免 Windows 换行转换破坏素材与清单哈希。
