# J25 / Guide · 双职业四章教学、图鉴与复盘

2026-12-26 上海。已交 `/root/j25` 合流。根 `D:/dnf`，`master@0ae590c`，已有未提交工作；本包只写 `.agents/plans/p4/next/J25/Guide/` 与 `.agents/tmp/p4-j25-guide/`。无 Unity/Player、真人、真实档或发布验证。未提交，未改根源码及候选。

## 合入

以 J23 终版 `.agents/tmp/p4-j23/Project/` 的独立副本为底。清单 SHA-256 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。先复核五目录 1,994 项原件与私有副本相等，再在私有副本改动。只应用 [Guide.patch](Guide.patch)，SHA-256 `588b01d3b29076f3b896e0e21421b07feb961504385dc16a2bbfa396a1dd872e`；工程相对路径，独立工程内 `git apply --no-index --whitespace=error <补丁绝对路径>`。比对 [changes.sha256](changes.sha256)。五个已有脚本加 `Features/guide/JourneyTips.cs` 及固定 `.meta`，不含地图、输入规则、技能逻辑、终局模拟或外层开关。回退仅在副本上反向应用同补丁，或从冻结 J23 重新组装。

- `GuideHud` 展示四章与单人六阶段、战前逐房提示、道场章节技能及当前键位。`JourneyTips` 每次读取当前职业和 `InputProfile`，基础教学无需任选技能；当前角色 `SkillChoices`、`CreateBuild()` 和 `skillLoadout.Resolve()` 决定未学、待装、未绑或可用状态。召唤师显示火狐、铃鸮、矿甲犰前置条件，回哨从任一伙伴起手；剑士招架须先精挡。只有按键实际绑定才显示按法。
- `CodexBook` 的 12 类敌人保留分期、追震、泄压、潮印等变招，各招读取实时职业提示。`CodexPage` 仍从当前席位目录重建掉落，不缓存旧键。`BattleReport` / `ReportHud` 按最后受击、铜栓、潮印和两岸给复盘，护阵读交互键，矿甲犰用防御键。保留敲钟优先、手击破墙、亲自踩盘、正面精拦反震、镜卫绕背；终局只建议基础操作。

## 离线证据

工程根执行 `python -B -X utf8 .agents/plans/p4/next/J25/Guide/run.py`。锁住 J23 的 166 个编译/表输入，在全新私有目录实际应用补丁，以 J07 Windows64 引用与符号离线联编 165 个战役源；0 错，只有 `M4Game` 原 3 项 CS0169。规则探针另取 [skills.sha256](skills.sha256) 中 J25/Skills 的两个实际投影源，使用 .NET 8 和 [Check.cs](Check.cs)；优先按哈希读取 Skills 私有副本，若后续变更则用首次通过的 `run-oj4g8fjl` 固定输入。合成角色路径只在新建核验目录。

首次长键检查发现左右 Shift 同时绑定落羽和铃鸮时超过单行预算；缩短分隔和说明后，`run-oj4g8fjl` 与 `run-_jrya9on` 均过，三份清单/记录逐字节相同。[lessons.tsv](lessons.tsv) 720 条，SHA-256 `f0390db32b02ff2f7b0e858924c1f12175ba030aed95fd0f305b0737bd4c131d`。两职各默认、改键、冲突覆盖解绑、长键共 8 组，逐组 12 间非首领房、4 章首领和终局、29 图鉴动作、21 种受击或兜底、2 岸、21 条槽位记录；另断言重试清最后受击、仅达级未学、未达级早发、三槽互换和第四招替换不残留。

技能页宽度检查为文本单位估算；复盘受击事件用合成输入喂给真实观察器，未验整场战斗、界面渲染和实机手感。四章开放、职业机制和试炼实际可通关由 J25 合流后同版核验。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在本包交接。
