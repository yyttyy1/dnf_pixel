# G12 · J34 同版离线核账

2026-12-27 上海，`D:/dnf master@0ae590c`。只读复核 `.agents/tmp/p4-g12/audit-0c43pvk9` 的封存结果。`before.sha256`、`after.sha256` 与 [J34 的 1,488 项清单](../J34/evidence/candidate.sha256) 均为 `a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78`。另一目录 `audit-nuzqdxzd` 是 J30/Fix 开发版，不混算。

**已核对的原始记录**：[汇总](evidence/results.json)；[封存文件指纹](evidence/local.sha256) 相对上面的 `audit-0c43pvk9/`；[本包指纹](evidence.sha256) 相对本目录，不含自身和本文。

- [对账表](evidence/comparison.csv) 对 [G09 预期](../G09/expected.csv) 共 1,650/1,650 行 `MATCH`，18 条路线、270 行 `win`。逐行核职业、路线、方案、步骤、动作、ID、等级、权益数、碎片数；职业/路线/方案/步骤组合无重复。期望文件与本次 `g09/expected.csv` 逐字节相同。与原 `g09/summary.json` 一致；另有 378 行装备面、52 行伙伴、67 行信号、9 组双席。
- P21 33 例、441 行，P37 6 路 102 例；本次 `cases.csv` 和各自的 `ledger.csv`、`samples.zip` 与 [P21](../../prep/P21/) 和 [P37](../../prep/P37/) 对应文件逐字节相同。
- P75 [单人结局](evidence/endings.csv) 24 组各含首战和重战，共 65,592 ticks，均为 50 级、结局标记 1、写锁恢复、重战不变。[迁档](evidence/migration.csv) 16 种，`preAck/pendingEcho/ack` 合计 4/8/32；原日志含 32 行 `RECOVERED`。`rejectedImports=3` 是 [run.py](run.py) 写入的常数，不作独立计数证明。

**复核与恢复**：`source/` 的 252 个源及配置文件逐件等于 J34 对应条目，`g09/` 中同路径文件亦相符。读对账表和预期表用 `utf-8-sig`；原始文件按字节核 SHA-256。核账需要 [J34](../J34/progress.md) 的本机隔离工程和同级 `candidate/delta/removed.sha256`，以及 J30/Fix、J26 清单与回放、G09、P13/P21/P37/P75 的指纹锁定输入、.NET 8 和 Unity 2022.3.62f3 的托管引用。原始临时工程、存档、日志和编译输出不进 Git。

**调用契约**：`run.py` 是离线核账库，没有命令行入口。仓库根新开 Python 进程，避免以 `run` 名导入导致 P21 同名冲突。本轮只读实测 `runpy.run_path` 加载、`inputs()` 核对 46 项、`rows()` 读取现有 CSV。下列重放流程供后续恢复，调用者负责建立新目录、保存返回值和比对前后清单：

```python
import json, runpy, tempfile
from pathlib import Path

g = runpy.run_path('.agents/plans/p4/next/G12/run.py')
inputs = g['inputs']()
g['WORK'].mkdir(exist_ok=True)
root = Path(tempfile.mkdtemp(dir=g['WORK'], prefix='audit-'))
before = g['project']('j34', root / 'source')
(root / 'before.sha256').write_bytes(before)
result = g['replay'](root, 'j34')
after = g['project']('j34')
(root / 'after.sha256').write_bytes(after)
if before != after or inputs != g['inputs']():
    raise ValueError('G12 input drift')
(root / 'results.json').write_text(json.dumps(result), encoding='utf8')
```

**快照导出已单独复验**：原核账目录无快照包。`rows()` 原用 `utf8`，P21 首键带 BOM 变成 `\ufeffcase`，`fixtures(root)` 取不到 `case`。现只改 CSV 打开方式，使用 `utf-8-sig` 并交由 CSV 库处理换行。若需导出，在上述新目录核账完成后单独调用 `g['fixtures'](root)`，目标 `fixtures.zip` 须不存在。

在 `.agents/tmp/p4-g12/fixtures-x4tiosd2/` 用 `audit-0c43pvk9` 中的 183 个输入文件建立两个隔离副本。`original/` 保留 P21 有 BOM、P75 无 BOM；`flipped/` 互换两表 BOM 状态。两次各导出 246 项，均解包复核 CRC、逐项 SHA-256 及内容：P21 33 例 × 6 份，P75 24 组 × 2 份。两版 ZIP 和[逐项清单](evidence/fixtures.sha256) 分别逐字节一致，ZIP SHA-256 `a11d707572196268347b9e5959a9ef0bb7d5dd4bd644d47f0fcd96592dbf8ee1`，清单 SHA-256 `536ec75189fd7fe64cdef0aa239c1f8284240db514b10cd233639fea40190a8f`。原 183 个文件及 46 项库输入在导出前后均不变。ZIP 仅存本机。

本轮没有重跑编译或游戏，结果仅覆盖原隔离源与离线夹具。未验证新增界面、五镇、实体双机或真人体验。token 用量或压缩阈值不可读取，无法精确判断 90%；在本目录交接。
