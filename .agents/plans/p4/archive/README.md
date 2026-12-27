# P4 冻结源码还原

在封存本目录的 Git 提交上，从仓库根目录运行下面的命令（Python 3.8+、Git）。目标目录必须为空或尚未创建。省略目标目录可仅校验；提交前可加 `--index` 从暂存区读取。

```powershell
python .agents/plans/p4/archive/restore.py j34 ../P4-J34
python .agents/plans/p4/archive/restore.py sword ../P4-Sword
```

| 参数 | 内容 | 文件数 | 原始清单 SHA-256 |
| --- | --- | ---: | --- |
| `j34` | J34 冻结版 | 1488 | `a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78` |
| `sword` | J34 加剑士入口、14 个界面包及五套主镇 | 1557 | `c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6` |

工具从 `HEAD` 读取 `j34.sha256` 或 `sword.sha256`，默认取仓库同路径文件。`sources.json` 按内容哈希指定其他来源；`common/`、`j34/`、`sword/` 只保存需要补齐的原始文件。工具直接读取 Git 对象，必要时恢复原始 CRLF，按清单逐件验证 SHA-256 后写出，并回读核对全部文件及路径。后续提交若改动了来源文件，请切回封存提交再导出。

使用 Unity 2022.3.62f3 打开导出目录。首次导入需由 Unity 解析包依赖。以上校验只验证源码和资产，运行验收另计。
