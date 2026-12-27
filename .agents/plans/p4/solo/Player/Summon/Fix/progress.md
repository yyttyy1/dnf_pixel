# 终局通用绘制兜底 · 2026-12-27 上海

`D:/dnf`，`master@0ae590c`。本轮按龙的最新范围只交剑士 Windows 单机包可用的独立运行时差分。Unity / Player 权限已释放，本轮未启动两者；无玩家档、合成档、设置、共享源码、候选、导入器或旧证据改动。J34 可独立接入本目录的 `FinaleStage.patch`。女召唤六段回镇、存退、首胜与重开复验后置。

旧 `.agents/tmp/p4-solo-player/Summon/solo-iyz8v0g1/driver-zwnxnyb7/finale.log` 第 50 行报警，第 51 行开始空引用，`NullReferenceException` 与 `SummonArt.Draw` 共各 582 次，虽有 PASS 字样也不是通过。`InitFinale` 原本在任一图缺失时提前返回，导致 `SummonArt.Draw` 写入未初始化的 `shadow.enabled`，剑士也会丢失预警和首领绘制。

差分仅改 `Assets/Campaign/Runtime/Features/finale/FinaleStage.cs`。五图独立处理，缺背景沿用试炼塔底，缺影/环在初始化时生成，保留原倒流预警带。主图缺失或尺寸错误时优先复用 `P4/duel/eraser` 抹平者闭壳图，双图均坏时绘制 21×21 面甲剪影。无改判定、时钟、战斗数值或存档；保留缺图告警，释放新建精灵与自有纹理。此差分不修导入器，导入修正另由资源负责人交付。

| SHA-256 | 对象 |
| --- | --- |
| `0e5fcc94692cba320c96a111ecd7c6b7e9b096e8809ad26b9a678345a6310fb5` | J30/Fix 原始 FinaleStage.cs |
| `e0f755876835190a2df0f7bdd5ab9164af8d6b1d8045da1bf0dd214f243b3a06` | 贴后 FinaleStage.cs |
| `8caf25e7a9bcbb1c721dd14839c57e410bdb1ed6e6928ca29a213ac5edbfdfd2` | FinaleStage.patch |
| `2d5740604e5c1e77831ce6bda083ae2878914962c4dc3249d1eb33c44f4bf5ae` | 本次离线编译 DLL，仅作佐证，不进入分发 |

在仓库根执行 `python -B -X utf8 .agents/plans/p4/solo/Player/Summon/Fix/check.py`。脚本在私有新目录按字节核验应用、回退和重贴，再读取现有 J30/Fix Win64 非编辑器响应文件，以 Roslyn 对候选 Campaign 源码加单文件补丁离线编译，不注入驱动。2026-12-27 `.agents/tmp/p4-solo-finale/check-rue7yxo4/` 三次指纹均符合，编译返回 0，`compile.log` 0 字节，DLL 929280 字节。静态复核兜底图 21 行、各 11 半列、441 点全部可寻址，几何示意见该目录 `mask-review.png`。无实机渲染或游戏通过结论。

接入在仓库根用 `git apply --directory=.agents/tmp/<隔离项目相对路径> .agents/plans/p4/solo/Player/Summon/Fix/FinaleStage.patch`；撤回加 `-R`，均核实上表指纹。第一次验证在非独立仓库子目录直接 `git apply` 返回 0 却略过差分，已由指纹拦下；`check.py` 改用仓库根显式指定目标目录验证通过。不重复贴。token 用量或压缩阈值不可读取，无法精确判断 90%。
