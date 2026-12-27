# J07 · 独占合流与 Windows 构建（2026-12-26，上海）

`D:/dnf`，`master@0ae590c`，输入为当时未提交工作树的五目录。只改 `.agents/plans/p4/next/J07/` 和 `.agents/tmp/p4-j07/`，未改正式工程、触碰玩家档或提交。最终判定交龙；独立检查分别见 `Replay/` 与 `Checks/`。本记录只覆盖集成、导表和构建。

## 工程与接入

- `T=.agents/tmp/p4-j07/`；`T/Project/` 独占工程副本。复制前后对照五目录 `Assets Config Packages ProjectSettings Tools`，保留已有 12 页冒险册、战报、机动、角色切换和真实回调。按 G02 → G01 → J03 顺序应用各 `apply.py`；再接 J04、J05、J02 `bell.patch`、`tempo.patch`，最后 J01 `integration.patch`、`Runtime/`、`Resources/`。不重打 `Matrix.cs`。J06 `copy.csv` 落 10 处，仓库 2 处保留正式工程已正确的十二槽及三预设说明，替换终局“额外技能槽待审”。
- 唯一手合的 J01 补丁文件 `CampaignHud.cs`：前场世界先分流，设置和暂停先于前场 HUD，再轮到 `DrawAtlas`。`TownAtlas` 只在 `game.Walking` 时开页，若已离镇关闭陈旧页。`Campaign` 只把已选修复路线的勘察、简报、`C1-04` 按创建时的已有选项编号登记在原址；`CampaignTown` 保留第 0 行返回，第 1 行按进度复用南门的实际动作，无新增结算或存档字段。原位补 11 份稳定 meta，核 519 个唯一 GUID。

## 复验和指纹

仓库根运行 `python -X utf8 -B .agents/plans/p4/next/J07/merge.py --run another --frozen`；新建 `T/another/Project/`，已存在则拒绝。需 Python 3.12+、Git、Node、同版八包。`--frozen` 从 `T/source.zip` 按 `T/source.sha256` 逐项读取；去掉时从实时根复制，须比对指纹再认同版。加 `--build` 运行隐藏的 Unity 2022.3.62f3 `BuildCampaign.Build`。从工作树 `replay-build-input/` 及从快照 `restore/` 重跑前半段，均得同一候选指纹。`node Tools/export-campaign.mjs` 和 `--tables` 分别重导后对应 `--verify` 均通过，旧 `node Tools/export-config.mjs --check` 通过。

清单 SHA-256：相对路径 `/`、Unicode 码位排序，UTF-8 每行单文件 SHA-256 小写、两空格、相对路径、LF。以下文件均在 T 下，[48 项差异](changes.sha256)除外。


|对象|清单或文件名|SHA-256|
|---|---|---|
|复制输入 · 1,767|`source.sha256`|`1fc75794fc4cfe0d50698e8bb168eb0a9b1031c8b218d55da51f5f995a048546`|
|输入快照|`source.zip`|`6f16f9b3d1c2a45315ec0ac42f38b9fc17ea4b57775cea2e6b1b1debc53792eb`|
|合流后 · 1,787|`candidate.sha256`|`61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`|
|构建后 · 1,787|`built-input.sha256`|`61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`|
|修改 28、新增 20、无删除|`changes.sha256`|`19a6194e9ca9d22de4d2bef7339caba1625d1b490ba544410e055fa17fc5a3f9`|
|战役数据|`Campaign.json`|`dbaa2b5d5be6a8524c1f5b739860860126e65ffd2863229e4cc8aa36c09913b8`|
|战役常量|`CampaignTables.cs`|`6200ef554956ffb60a01d0b8887975b4431785f8ea8d4ed6c73472aad1a17275`|
|构建目录 · 154|`player.sha256`|`80a142372c10d9ce067841dcfe5f7fa541a6951de62a8f0fdfb4d97d26bdfd01`|
|可执行入口|`Campaign.exe`|`f5f73d8616a2500e0fb0223d83774e2d7f6a74c1bbdad772f4fefc9bf5812036`|
|战役程序集|`DnfPixel.Campaign.dll`|`154a8d701691ae3a94476408c33d38dc321ce84fff576c85eb2d63d9dc73767c`|

`T/build.log`：519 项资产导入，47 个音频导入参数检查，Windows64 `Build Finished, Result: Success.`，`M4 player ready`，日志末行记录返回 0。`T/Project/Builds/Campaign/Campaign.exe`；清单覆盖该目录全部 2,668,380,650 字节（含 Unity 的 DoNotShip 调试信息）。构建时未生成 `CampaignProfile/`，仅交付内部候选；实机另复制完整目录到新隔离路径再运行。未据编译或资源检查代填真人、实听或双机结论。

回退：保留 `T/source.zip` 与候选分开，不在当前工程上逆向覆盖。角色 v4 与旧版分目录，旧档恢复按 [G02 回退说明](../G02/progress.md)，不把 v4 写回旧版。token 用量或压缩阈值不可读取，无法精确判断 90%；项目级交接由龙汇总。
