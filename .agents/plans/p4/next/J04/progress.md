# J04 · 角色名册与存档隔离｜2026-12-26 上海

**离线差分已交，待 J07 合流、J08 实机。** `D:/dnf`，`master` / `0ae590c`。独占本目录，无共享工程改动、无提交。输入为 `.agents/tmp/p4-baseline-1226/source.zip`，`sources.sha256` 指纹 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8`，抽取的 165 个文件逐个验哈希。未访问真人档、未启动 Unity 编辑器或 Player。

[J04.patch](J04.patch) 只改 `Assets/Campaign/Runtime/Features/` 下两处，接口与磁盘格式不变：

- `roster/CharacterRoster.cs`：初始化新档后若发布失败，仍持名册写锁，核对名册未变化后仅清理此次新 ID 下的进度、临时文件和备份，非递归删空目录。遇占用、链接或无法确认发布状态时保留文件，不动原角色。
- `bounty/BountyBook.cs`：待保存镀金不再显示已达成，仍可 `Save(-1)` 重试。主档回退后只显示该档实战记录支持的奖章、佩戴与镀金，旁档原件保留。

## 复跑与实测

在根目录运行 `python .agents/plans/p4/next/J04/verify.py`。默认用 Unity 2022.3.62f3 附带的 Mono 和 C# 编译器（可用 `--editor <Editor目录>`），临时目录在包内 `tmp/`。`--baseline` 复现原缺陷并以非零返回；`--with-g02` 在独立副本附加 G02。指纹由脚本对本次编译的战役源码及 Campaign.json 逐文件计算，非构建指纹。

| 代码组合 | 结果 | 战役源码及配置 SHA-256 |
|---|---:|---|
| 原快照 | 103/106，失败为建角残留、锁写假镀金、回退后旁档超前 | `404131a8af76fd3d2b8f6a33d3f9f4ea2adfe0bd22008e68b9d9fad62aa5ed6b` |
| J04 | 106/106 | `0e76a79889761fac5b6f4cb73b050f548c1e3f3687b1736a44843b9daecca8ef` |
| J04 + 当时的 G02，v4 新写 | 106/106 | `940940b6ab18836e5ecae3925cef97471879a15e431c81397113500a5f74633f` |

[Generate.cs](Generate.cs) 用旧工程规则和快照内 `regression/WriteLegacy.cs` 生成 v2 桥路救援、钟路普通通关与改键。再用 [Checks.cs](Checks.cs) 跑战役实际 `LegacyImport`、`CharacterRoster`、`Campaign`、`WardrobeStore`、`BountyBook`：

| 检查组 | 数量 | 核对点 |
|---|---:|---|
| v2 复制档、显式 `.bak` 入新席 | 49 | 预览改档拒绝、源与原席逐字节保留、已耗绳不补、A/B 预设与装备实例、全半角重名、归档恢复、改名和切回三席，镇景与旁档独立 |
| 名册 | 10 | 新席落盘后注入异常、满席恢复拒绝、名册备份可读、双坏禁写 |
| 衣橱和委托 | 7 | 锁文件不生效、解锁重试、双旁档损坏后分别读备份，修复保留坏件与有效备份 |
| 首胜、修复、普通首领 | 23 | 进度写锁下不能离场或提前获奖亮灯、勘察不计击杀、重试只亮镇口、镀金旁档写锁、回退至首领战前再保存 |
| 救援 | 17 | 写锁时全街不亮、重试亮全街、同场再次触发不重复发奖，重开仍生效 |

战斗夹具注入清场或撞墙事件，不注入奖励和灯；绕过前场行走，非真人手操。旧快照未接通 Atlas/ReloadRoster，夹具只为编译提供占位，排除 `GateBellHud.cs`、`ForemanHud.cs`、`SummonHud.cs` 三份无关的未联编 HUD。切角通过重新打开名册、战役和两旁档验证；未执行 IMGUI 点击或重载场景，未验证断电。强化由 G02 负责。

## J07 接入和回退

1. 在 `D:/dnf` 运行 `git apply --no-index --check --directory=<候选相对目录> .agents/plans/p4/next/J04/J04.patch`，通过后去掉 `--check` 应用。补丁 SHA-256 `545afcb0e7ae1e7a1af7ecc7b9fe87556253bd66299ebd96386db0e414347866`。
2. 父级 `ReloadRoster()` 重载场景或重建战役、事件订阅、衣橱和委托对象；按键和声音仍属本机。合流后 `python .agents/plans/p4/next/J04/verify.py --candidate <候选目录>`，此模式只读候选的 Runtime 源码和战役配置，不补桩、不再应用差分。J08 实机复测导入确认、归档恢复、切角重启、锁写重试与两席外观、镇灯、称号。
3. 代码回退对同一副本使用上述 `git apply` 加 `-R`，先 `--check` 再执行；若已合入其他不兼容差分，用锁定输入重建。合成档回退可在名册切回原席再归档导入席，v2 原件未被覆盖；v4 回退另按 G02 方案，不能将 v4 交旧写入器。

token 用量或压缩阈值不可读取，无法精确判断 90%。本包记录供主会话统一交接。
