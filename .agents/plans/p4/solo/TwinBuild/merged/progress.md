# TwinTown 双职业三案 · Win64 离线预检

2026-12-28 上海，`D:/dnf`。铜铃青釉、纸墨游记、绯红战徽已合入双职单机候选，离线预检通过。**未启动 Unity、Player，未出包，未验三案实机显示和操作。** 原预检与旧包保留。

| 对象 | SHA-256 |
|---|---|
| [TwinTown/Solo 原件及回退](../../../game/TwinTown/Solo/candidate.sha256) | `f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f` |
| `run-135lwgrj/inputs.sha256` 构建副本 | `4a3ab38e8f745b7134fde870db4c946c1cc7f92f60f491135d0dd28816d83ca2` |
| [qa-w86pphxk/preflight.json](proof/preflight.json) | `26574427dc9fd402b09efdaf4fc9d708dc959be6fd93ce7f427108aeb960bfdb` |

`.agents/tmp/p4-twinbuild/run-135lwgrj`：2,077 件原件，相对 EchoJoin 有 [29 件变化](proof/ui.sha256)（17 替换和 12 新增）。[副本差异](proof/delta.sha256)仅 199 张 2D 纹理的导入元数据与两个离线依赖文件；6,443 件本地包文件逐一校验。`rollback/Project` 和同级独立 `restore-iqgqyr13/Project` 实体恢复至合流版，逐项与上表首行一致。拆除三案回退 EchoJoin 的记录见 [TwinTown](../../../game/TwinTown/progress.md)。

四组托管编译 1、382、49、10 源，0 错误、4 条既有 CS0169；1,060 个 GUID、404 项 Resources（199 张 PNG、116 段 WAV、89 项文本或二进制资源）、五景与十页入口检查一致。116 段为原清单，未含新选稿台。`ship.preflight` 独立读回通过。[名册](proof/menu/run.txt)以合成档核对默认剑士、新建召唤、双职重开、改键、活动首通、旧档与单机隔离；[终局](proof/finale/run.txt)两职各 229 套 × 两入口，回响与试炼各 18 次重试。未将原版各 274 项菜单算入新版。[audit-gmi3scju](proof/gates.json) 拒绝 10 类异常，116 行模拟导入及三份随包说明检查通过。真实导入、名册绘制、三案切换、页面与两职完整实拍需同版另验。

```powershell
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/twin.py --source .agents/tmp/p4-game-twintown/merge-m3pygf0l/Solo --pin f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/twin.py --undo run-135lwgrj --pin f74c4cb07721a084712034b713798241282711a850b43cd92f37afe3e3e2b82f
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/check.py run-135lwgrj qa-w86pphxk
```

首行新建副本，后二行针对本次已有目录独立复核。后续见[构建和实拍条件](../progress.md)，仅在龙另行放行后进入。此页兼阶段交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
