# J16 · v0.75 四章合流 · 2026-12-26 上海

工程 `D:/dnf`，`master@0ae590c`。**隐藏 Windows 构建成功，构建前后同版**。本记录覆盖独占候选合流、表源、内容引用、编译和构建。新档到终局与重进见 `Checks/`，v4 → v5 与包间接口见 `Audit/`。最终放行由龙负责。本包未接回根工程、未启动 Player 或接触真实档、未提交。

## 合入与回退

`T=.agents/tmp/p4-j16/`，`T/Project/` 为独占工程。只从 `.agents/tmp/p4-j07/Project/` 复制 `Assets Config Packages ProjectSettings Tools`，复制前后及新副本 1,787 项均与 J07 `built-input.sha256` 相同。`T/rollback-j07.zip` 为本次从这五目录另存的完整回退包，已经逐项读回校验，不用早于 J07 的旧快照。恢复到新空目录后按 `T/source.sha256` 核对；v5 测试档不可降级，回退到 J07 时用升级前的独立 v4 副本。

1. J12 `shared.patch` 先接裂谷 7 条出生记录及战报建议，覆盖本章 3 个脚本并加水花图集。J02B、J11、J13 的最终差分只涉及各自专属文件，依序合入，深庭增加判定图集。
2. J10 → J09 `--with-j10` → J15，带轨铜材料图、传闻导航与南门交班。G03 → G04 → G05，共用一次 v5，预设反面、精炼与回响三项入口均保留。`Pending` 兼容山门重试、回响、首章和地区结算。
3. J14 增量 `Assets`、`J14.patch`、`LegacyLabels.patch`，`GearCard` 同时保留 J14 图标与 G03 反面说明；首章预告及前沿边界兼容。为 J15 三个新增运行脚本创建稳定 meta。11 包未引入检查夹具。`changes.sha256` 修改 41、新增 137，无删除，回退清单与 178 项差异合并逐项等于候选清单。

## 复验与范围

工程根使用 `python -X utf8 -B .agents/plans/p4/next/J16/merge.py <步骤>`。新工作区依次 `merge` → `verify` → `compile` → `build` → `record`。需要同一版 J07 工程和 Windows64 编译引用、11 包、Python 3.12+、Git、Node、Unity 2022.3.62f3。`merge` 只接受不存在的 `T/Project`，`build` 拒绝已有输出。只读复验可用 `verify`（报告写入 `T/content.json`），勿重新合入。清单格式：按相对路径 Unicode 排序，文件 SHA-256 小写、两空格、相对路径、LF，UTF-8。

- `node Tools/export-campaign.mjs`、`--tables` 重新导出后各自 `--verify` 通过：90 级、8 技能、12 怪、18 招、16 房、12 槽、40 奖励、6 节拍。`node Tools/export-config.mjs --check` 旧表通过。590 个唯一 GUID，主场景 14 条项目引用均存在，`combatConfig` 绑定本版 `Assets/Data/Campaign.json`。
- `content.mjs` 复用项目 M4 校验器的 `referencesOnly` 模式处理实际旧表，引用错误 0；旧任务和奖励表不适用。旧版 20 个、战役 32 个逻辑帧均有唯一图像。**旧表完整来源检查仍有 1 项**：旧 `Config/Item.csv` 的断门锋未列配方，严格模式 `NO_SOURCE`，引用模式为警告。正式战役 `Config/Campaign/Recipes.csv` 有 `gatebreaker_edge`，`C1-04` 给 `gate_shard` ×1，足够制作。对本版战役 JSON 另验 31 件物品来源、14 配方逐项材料与解锁；含 2 件来自可选池，非保证掉落，逐项可得不等于同时持有。
- `T/compile.log`：按 J07 Windows64 的 Unity 目标引用和宏，用 Unity Roslyn C# 9 联编 152 个战役运行脚本，0 错误，3 项原 `M4Game` 未用字段 CS0169。`Checks/` 独立同版合成新档通过普通追击 AAA 16 房、36 笔、90 级、终局重进与复战无重领。不是 J17 72 路回放，也未代验真人、双机、听感和界面。

## SHA-256

| 对象 | 摘要 |
|---|---|
| `T/source.sha256` · J07 1,787 项 | `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f` |
| `T/rollback-j07.zip` | `957f430a03aed9c9bc5bd2fa283df11b2be97aa02702170b29c131422e605c05` |
| [changes.sha256](changes.sha256) · 178 项 | `37395fb3c3c0f2b892a39415625d04f8e630adcd276a8154288578d6cf7c37ea` |
| `T/candidate.sha256` · 1,924 项 | `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60` |
| `ChapterSpawns.csv` | `911655ba2e549c885cce7d7b8af145b1cb30c0ad32c050ba8de004c5ffb3e644` |
| `Campaign.json` | `10de2a98dd8f16b04037f5504b8c5d4611acf3631924280212b627d38cb4f077` |
| `CampaignTables.cs` | `6200ef554956ffb60a01d0b8887975b4431785f8ea8d4ed6c73472aad1a17275` |
| `T/built-input.sha256` · 1,924 项 | `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60` |
| `T/player.sha256` · 154 项 | `43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b` |
| `Campaign.exe` | `f5f73d8616a2500e0fb0223d83774e2d7f6a74c1bbdad772f4fefc9bf5812036` |
| `Campaign_Data/Managed/DnfPixel.Campaign.dll` | `3b20244352caf7492be1958c8b8dfd04815655c5c7e411836506738bf0bcefbf` |

`T/build.log`：Unity 2022.3.62f3 隐藏 `BuildCampaign.Build`，590 个工程资源、47 项音频导入校验，`Build Finished, Result: Success.`、`M4 player ready:`，进程返回 0。入口 `T/Project/Builds/Campaign/Campaign.exe`，目录共 2,800,600,618 字节，含 Unity 调试目录，无 `CampaignProfile`。Unity 入口壳与 J07 同摘要，区分版本用 `player.sha256` 及战役程序集。token 用量或压缩阈值不可读取，无法精确判断 90%；独占交接记录在本文件，共享交接由龙维护。
