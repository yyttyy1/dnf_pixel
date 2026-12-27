# P85 · 双影馆接入预制（V15-Join）

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。原 P85 已在隔离副本完成离线编译和单人双职回放。本次只归档并逐项核对 22:16 的 `test-fta5oytn`，没有重跑或改动运行代码、安装接口。结果限于 P80 取样加 V15 公共层，不代表 P88 累计版或正式 V15 签收。

## 交给 P88

- [join.py](join.py) 的 `apply(project)` 接受未冻结、无旧镜馆的独立 `Project`。公共层须已接 P56 摆渡牌、P57 `SideStore(..., 15)` 和 P72 名牌。单独重建时先执行 `P88/join.py` 的 `common(project, 15)`；从已装公共层的 V14 副本升级时用 `bump(project, 14, 15)`，勿重复装公共层。
- 仅调用一次 `P85.apply`：依次装 P48/P64 馆与图、P50/P69 回看与声音、P86（含 P49）双人层、P87 观察器，最后接 [道场](Runtime/MirrorDojo.cs)与[失焦和退出](Runtime/MirrorFocus.cs)。不要再叠装这些层。已有镜馆、上下文不匹配或目标冲突时停止，另取干净副本。回退弃用试装副本，恢复 V14 和迁前档副本。
- 独立安装命令：`python -B .agents/plans/p4/prep/P85/join.py <已备好公共层的私有Project路径>`。`install_mirror`、`install_review` 是分层入口，不能在完整安装前再预贴。

## 复验与证据

在工程根运行 `python -B .agents/plans/p4/prep/P85/check.py --phase full`。需保留 J30 清单与 P80 `build-ad63cws_` 候选、同批上游包、Python/Pillow、.NET 8 SDK 和 P19 使用的离线编译器及引用。脚本校验 J30 清单后按 P80 清单复制所需文件，在 `.agents/tmp/p4-prep-p85/test-*/Project` 用合成档验证。`--phase core` 不含双人、观察器整合和道场联测，不能替代 `full`。

[evidence.sha256](evidence.sha256) 路径相对工程根。记录归档时 P85 文件、基线与依赖清单指纹及原 `test-fta5oytn/` 的本地凭据。日志、响应文件和合成档仅保留在 `.agents/tmp/`；响应文件含原副本绝对路径。原副本三份清单以该 `Project` 为基准，归档时已逐项核对：

| 证据 | 结果 |
| --- | --- |
| `delta.sha256` | 100 项差分（42 C#、40 meta、15 WAV、3 PNG），均包含在接线快照中 |
| `wired.sha256` | 358 项接线快照，含 278 个 C# 文件 |
| `Project/inputs.sha256` | 281 项；278 个 C# 含 `HeroIdle.cs`，另有配置、编译参数和检查脚本 |
| `Project/runtime.rsp`、`runtime.log`、`probe.log` | C# 9 运行库实际编译 277 源，未计入 `HeroIdle.cs`。运行库和探针各只有 `M4Game` 三处 CS0169 未使用字段警告 |
| `Project/play.log`、`play.tsv` | **252/252 PASS**：剑士道场 22、摆渡及完整流程 103；召唤道场 22、摆渡及完整流程 105 |

已核 `check.py`、`Runtime/` 两源和 `Verify/` 三源与原副本一致。两职均验证道场早期三段练习及返回、摆渡牌缺图回退、改键与失焦取消、失败重试、完整两轮 889 拍无缺帧、写锁解除后仅领一次名牌、再通关只读及重载。回看含逐帧、快进、倒退、事件跳转和四分之一速，不重放战斗音或重复结算；退场清理回看和镜馆声部。剑士开声、召唤静音。

界面用 [Capture.cs](Verify/Capture.cs) 记录绘制调用和输入，未做 Unity/Player、实机画面、听感或真人验收。双人层参与编译，`MirrorPair.Available()` 默认关闭；252 项不含双人 TCP 或实体双机。双人及回看专项分别见 P86、P87，累计兼容性另由 P88 核验。正式依赖与退版见 [links.csv](../../journey/future/links.csv)。

token 用量或压缩阈值不可读取，无法精确判断 90%。
