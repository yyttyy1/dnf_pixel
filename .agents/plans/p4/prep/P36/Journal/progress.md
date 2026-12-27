# P36 / Journal · 冒险手记离线兼容预检

2026-12-26 上海，`D:/dnf`，master@0ae590c。J26 发布对照加手记通过 P36；P38 + P39 同接 P73 与 P40，通过双职操作和 HUD 交叉回放。**额外游戏差分为零。** [11 项变更](delta.sha256) 对照旧 P36 隔离源，逐字节等于 P73 原 `changes.sha256`（改 7 个文件、新增 2 份源码与 2 份 meta）。接收方直接复用 P73 的 [wire.py](../../P73/wire.py)，不再叠贴另一份补丁。

仓库根运行 `python -B -X utf8 -u .agents/plans/p4/prep/P36/Journal/journal.py`，可加 `--stage release` 或 `--stage skills`。每次在 `.agents/tmp/p4-prep-p36/` 新建私有 `journal-*`，需 [P36 环境](../progress.md) 与 G08 的 .NET 8 离线编译器。[入口](journal.py) 先核 [输入指纹](inputs.sha256)（相对 `.agents/`），再按 P36、P39、P40、P73 各自清单逐件核实。输出与 [results.json](results.json)（SHA-256 `61a642af339bffb2a2493755be0f0882a5f82afae99ed69ad84eeab4c7d4d569`）对照。本轮临时根 `T=.agents/tmp/p4-prep-p36`。

合并入口全量复建实跑 `T/journal-dpv67b4d/`，`release.json`、`skills.json` 与下述两份分项实跑完全一致，退出码 0。

## 发布线

1. 新复制 J26 发布对照 2,154 项 `951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6`。在副本执行 P73 `apply(project)`，验证规则和 HUD 差分与 P73 两份原补丁一致后，再生成同级清单 `25b486aadc0ed2a7813637cb768b7bf72284ded462308d4f89261e950073c614`。
2. 沿用 P36 原 `compose` 接 P22、P30 及返城适配，逆贴验证回到含手记的原树。`T/journal-7mfftvob/integrated/Project` 摘要 `35aea21287462c8f29b15bd6be9ac4fc34dada2044cdd0f621e3fe4030d69bcd`。P31 隔离后的 `run-ixfocj1m/Project` 1,418 项 `7e2d67ade226b407ddbcb572c2ada6b0725ee1be7562ee4204e198f237a23166`。C# 9 以非开发宏编译运行程序集 1/185/49 份源码，另编 Editor 10 份。P20 索引、程序集、三组导表、719 个 GUID、14 个场景引用均过；规则摘要未变。
3. 原设置 104 项、迁入 123 项、手记 2,156 项通过；手记日志与 P73 相同。另用 [Migrated.cs](Migrated.cs) 读取上一步中文安装 ACL 拒写与重试后的合成树副本，召唤师、F1 普攻、1366×768、静音且总音量 29 均保留。追踪奖章后重读恢复主线，安装目录、用户档和备份逐文件内容未变。实际 ACL 限制由 P36 在迁入时施加，后续只读对照使用其数据副本。

## 技能线

`T/journal-skill-3dyjyin4/skills/Project` 自 P38 的 2,214 项 `7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b` 接 P39 → P73 → P40，得到 2,228 项 `9399dd93d86b14cf0b13baa5e7b7ebc371a0e9847a8ad0168f36bae4de509299`。另从干净副本反序接 P39 → P40 → P73，`Assets/Campaign/Runtime` 完全相同，含双方共改的 `Campaign.cs`、`CampaignTown.cs`、`CampaignHud.cs`、`WorldDriver.cs`。

- 手记 2,156 项原回放一致；P40 除依赖 P60 的 `Orders()` 动作场景外，其余原测试均通过。双职各 229 种装配和 1,832 个改键操作组合，`layouts.csv` 和三态 `panels.jsonl` 与原证据字节相同。
- [Switch.cs](Switch.cs) 以同一角色、路由和世界驱动来回切技能页 3 与手记页 4。测试副本仅替换实体键盘读键，记录控件复用 P40/P73 方法。剑士与召唤师各默认、K 交互及 J 第三槽改键两组，128 项通过：方向和槽键不串页、同帧返回优先、确认取消不写盘、技能保存保留临时追踪、取消追踪不动角色档、重启读回装配。

回退弃用新副本；J34 换同版源后先接 P73 再重算清单并走 P36，V12 需在正式 V11 基线复核。未更改旧证据或根工程，未提交。J29 正式权益、P60 实战动作、具体键鼠与字体、Unity/Player、真人、实体双机及发布均未验。token 用量或压缩阈值不可读取，无法精确判断 90%；仅在本独占范围交接。
