# J34 · 非开发源候选交接

2026-12-27 上海，`D:/dnf master@0ae590c`。只读封存 `.agents/tmp/p4-j34/Project`（下记其父目录为 `T`）。[候选清单](evidence/candidate.sha256) 相对 `Project/`，SHA-256 `a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78`，1,488 项：Assets 1,394、Config 48、Packages 2、ProjectSettings 23、Tools 21。对应 [G12](../G12/progress.md) 核账前后同一清单。未合后续 Windows 单机界面和五镇，不能据此签出玩家包。

**逐件复核**：`T/Project` 与 `T/r-zxs1_hc6/Project` 各 1,488 项逐路径、逐 SHA-256 与清单完全相符，两处 `build.json`、`audit.json`、差分及删除清单亦一致。独立源码归档前，候选 285 个 `.cs` 中有 136 个未在 Git 跟踪或可添加的 `.cs` 中找到同字节整文件，包括 `M4Game.cs`、`QuayWorld.cs`、`ExpeditionSettlement.cs` 和 `ProfileStorage.cs`。部分由补丁合成；这不代表补丁丢失。跨机使用应保留整份源码归档，并对照本清单恢复。

**源与差分**：[J30/Fix](../J30/Fix/progress.md) `69fc6c32…6389` 2,235 项为起点。相对其清单，[差分](evidence/delta.sha256) 33 项（增 8，改 25），[剔除](evidence/removed.sha256) 755 项，三处修复的 SHA-256 均保留；`QuayWorld.cs` 的 `bool connectedLobby =` 与 `(settingsOpen && !connectedLobby)` 各一次。未动 `Config/Campaign/` 或 `Assets/Data/Campaign.json`。按 [build.py](build.py) 取 J26 正式索引，接 P73 手记、P36 设置及迁档，依次合入 P74 Expedition、Join、Atlas Texture2D、Summon/Fix FinaleStage，再做 P31 隔离、P20 检查。不要复用 P74 旧 `export` 或 `joined`，也不要重复贴补丁。

**已存离线结果**：[build.json](evidence/build.json) 记录 2,230 项接线输入、移除 5 个依赖、四组编译源 1/219/49/10，源检查 755 GUID、14 个场景引用、四组索引零调试帧；Unity 和 Player 均 `NOT_RUN`。`T/v-eewqga1e/` 的 [回放汇总](evidence/results.json) 与原日志记录设置 104+7、迁档 145、手记 2,156、本机 127.0.0.1 TCP 回环 320 项。手记与回环日志哈希对应汇总字段。仅复核既有证据，未重建、启动游戏或实测实体双机、真人体验。[本包指纹](evidence.sha256) 相对本目录，不含自身及本文；[本机原件指纹](evidence/local.sha256) 相对 `T/`。

**恢复条件**：保留原始字节和换行。Git 可收脚本、上游差分及上述清单和摘要；清单不含文件内容。隔离工程、日志和编译缓存留在本机。仅有新克隆不能直接运行：需按 [P74 输入](../../prep/P74/inputs.sha256) 和 [P36 输入](../../prep/P36/inputs.sha256) 恢复 J26 开发/发布清单与两份 J56 正式索引、J30 清单、J16 Bee 目录的四份 `.rsp` 和两份 `UnityEngine.UI.ref.dll`，以及 J30/Fix 完整工程、`candidate.sha256`、`changes.sha256`、`compiled.sha256` 与夹具。需 Python 3.13、Git、Node、.NET 8 与 Unity 2022.3.62f3 托管编译工具。

输入齐备后在仓库根执行 `python -B -X utf8 -u .agents/plans/p4/next/J34/build.py`，写 `T/r-*/` 新目录；只有 `T` 尚不存在时才用 `--initial` 创建首份。比对完整清单后再接收；[replay.py](replay.py) 固定读取 `T/Project`，不自动切到新目录。回退只需弃用新副本，继续使用锁定的旧树，勿覆盖根工程或存档。token 用量或压缩阈值不可读取，无法精确判断 90%；在本目录交接。
