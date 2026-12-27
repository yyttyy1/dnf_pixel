# V13 后续开发本还原 · 2026-12-27 上海

[next.py](next.py) 配合 [Restore](../Restore/rebuild.py) 和 [archive](../../archive/restore.py) 使用。实测 Git 提交 `23da8d14844b093b3ed33272cbd182b4b54d1055`（树 `4f5201c36df3bfb79c7d68fad37f972e092cd9e5`）加本入口。从该树读取 J34、V11（含来源映射和 61 份补件）、V12、V13 及下表前五层。V13 在内存中重建，1,769 件，清单 `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`。不依赖旧临时工程，缺件或校验失败即停止。

| 来源 | 父本 → 输出 | 增量件数 | 工程件数 |
| --- | --- | ---: | ---: |
| Git | V13 → V14 | 76 | 1,836 |
| Git | V13 → HubJoin | 84 | 1,838 |
| Git | V13 → Party | 16 | 1,773 |
| Git | V13 → SkinJoin/skin | 56 | 1,815 |
| Git | SkinJoin/skin → SkinJoin/npc | 14 | 1,825 |
| 工作区 Merge14/Hub | V14 → Hub | 84 | 1,905 |
| 工作区 Merge14/Market | Hub → Market | 17 | 1,917 |

在仓库根执行。第一行仅校验 Git 五层；第二行是实测导出命令，末两层仅经 `--extra` 显式读取工作区，未归档到该提交。重跑须换新空目录。

```powershell
python -B -X utf8 .agents/plans/p4/game/RestoreNext/next.py --ref 23da8d14
python -B -X utf8 .agents/plans/p4/game/RestoreNext/next.py --ref 23da8d14 .agents/tmp/p4-game-restorenext/verified --extra Hub V14 .agents/plans/p4/game/Merge14/Hub 1c7e36b94e4a4915b5e2693d37d7ace4fa95f6669d8b2be3a9cf0679a7c0a9c4 --extra Market Hub .agents/plans/p4/game/Merge14/Market 460f6e547e82792cf73b6023fb9e958b277c7bf9127ed3d785ef049bb113d617
```

七层增量与全量清单匹配，导出后回读 `Project/` 共 12,909 件（Git 9,087 + 工作区两版 3,822）及 7 份 `candidate.sha256` 通过。复用非空目标、错误 Hub 指纹均返回 1。各层独立输出，回退直接取表中父本，V13 可用 [Restore](../Restore/progress.md) 另行导出。未运行 Unity 或 Player。token 用量或压缩阈值不可读取，无法精确判断 90%。
