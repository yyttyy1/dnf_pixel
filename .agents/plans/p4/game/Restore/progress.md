# V11–V13 开发本还原 · 2026-12-27 上海

从包含本目录的 Git 提交检出后，在仓库根目录使用 Python 3.8+ 和 Git。无需本机 J34、P74、P78 或 V11–V13 临时目录。首行只校验，第二行要求目标目录为空或尚未创建，会依次导出 `V11/`、`V12/`、`V13/`，每版各含 `Project/` 与 `candidate.sha256`。

```powershell
python -B -X utf8 .agents/plans/p4/game/Restore/rebuild.py
python -B -X utf8 .agents/plans/p4/game/Restore/rebuild.py ../P4-Game
```

[还原脚本](rebuild.py) 通过 [J34 归档](../../archive/README.md) 从 Git 读取 1,488 件。V11 使用[实际净增量](../V11/evidence/delta.sha256)，[29 项映射](sources.json) 复用 `prep/`，仅在 [V11/](V11/) 补齐 61 件（948,569 字节）。V12、V13 分别读取原包的 `overlay.zip` 与 `delta.sha256`。每版校验增量路径和哈希，重算全量清单，导出后回读文件内容与完整路径集。

实测使用 Git 树 `36b59ff06cf76622f4f2edc36b1a1cf99f71e05c`（`--ref` 指定，默认 `HEAD`）加本目录，从空目录 `.agents/tmp/p4-game-restore/verified/` 重建。4,961 件回读通过，三份清单分别与原开发本逐字节一致；重用非空目录被拒绝。

| 版本 | 修改 / 新增 | 文件数 | 原始清单 SHA-256 |
| --- | ---: | ---: | --- |
| V11 | 37 / 53 | 1541 | `1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf` |
| V12 | 27 / 110 | 1651 | `a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236` |
| V13 | 25 / 118 | 1769 | `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4` |

本次验证限于开发本源码与资产还原，未运行 Unity 或 Player。token 用量或压缩阈值不可读取，无法精确判断 90%。
