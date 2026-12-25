# M4 开发面板候选 · 接入与复验

对应 `docs/版本详细计划书-v1.md` §6.3。当前仅在 `.agents/plans/m4/dev-panel/`，正常工程没有面板。面板只在 `DEVELOPMENT_BUILD && !UNITY_EDITOR` 编译。开发 Player 的暮铃镇右上角显示“开发工具 · 仅内存”，点击开启；进入战斗前自动关闭，回镇再调参数。弹窗期间暂停游戏输入轮询，鼠标操作，不占用键位。开发档退出即清空。

## 复验

工程根目录运行。使用本机 Python 3、Git、PowerShell 7.1+、Unity 2022.3.62f3 自带的 Roslyn 和 Windows Mono 引用程序集、既有 `Builds/DuskTown/DnfPixelM3_Data/Managed/UnityEngine.UI.dll`（缺失时尝试 `Library/ScriptAssemblies/UnityEngine.UI.dll`）。安装路径不同可传 `--data <Editor/Data>`。不启动 Unity 或访问外部服务。

```powershell
git apply --check .agents/plans/m4/dev-panel/integration.patch
python -B .agents/plans/m4/dev-panel/verify.py
```

可追加只读的 90 级联调镜像；若本机镜像不同，请替换成现有、已完成等级补丁及导表的目录。

```powershell
python -B .agents/plans/m4/dev-panel/verify.py --levels .agents/plans/m4/integration/run-5tln3_wn
```

`verify.py` 在包内生成临时副本，只向副本应用 `integration.patch`，复制两个候选文件，编译全部 `Assets/Scripts`，检查 DLL 字符串和同程序集构造器正反编译，再由 `Run-Tests.ps1` 联编真实规则层和 `DevSandboxTests.cs`。90 级选项会替换副本规则层并重跑规则；四组完整编译基线是现有 10 级工程。临时副本随验证结束清理。`results.txt` 是通过项摘录。

## 接入差分（主会话合并时）

1. 对 `Assets/Scripts/Progression/ProgressionService.cs`、`Adventure/M3TownGame.cs`、`Adventure/M3TownHud.cs` 应用本目录 `integration.patch`。同批复制 `DevSandbox.cs` 到 `Assets/Scripts/Progression/`、`M3DevPanel.cs` 到 `Assets/Scripts/Adventure/`，保持同一运行时程序集。测试脚本不复制。两处 `partial` 与现有类共享私有实现，无需把发装备或修改档案的方法公开给发布版。
2. M3 Player 开发分支由 `ProgressionService.DevSandbox(config)` 自建唯一的 `MemoryStore`、`ProgressionService`、`WorldService`、`AdventureSession`。只接收配置，不接收现有服务、玩家档或路径。保存、离房、删档、退出及烟测重读都走内存。独立键位位于 `Application.temporaryCachePath/m4-sandbox/input.json`。此分支忽略 `-save-path` 与 `-input-settings-path`。发布版及编辑器保留原存档路径规则。
3. 旧 `-capture-m3`、`-m3-shot`、`-m3-smoke` 可发奖、修复或触发隐藏事件，因此差分将其移出发布 Player。开发 Player 的非空路径参数仅作触发，改为固定缓存目录 `m4-sandbox/capture.png` 与 `m4-sandbox/smoke.txt`，避免指向玩家档。旧编辑器诊断入口仍保留。采用此差分后，原 M3 独立烟测脚本须改用开发构建并读取缓存目录；内存重开不能验收跨进程磁盘持久化。正式发布版不传上述诊断命令。原有 M0–M2 场景及其命令不在此包范围。

## 已接入的规则与边界

| 功能 | 实际实现 |
| --- | --- |
| 跳关 | 取 `Config.dungeons` 与 `BattleSimulation.RoomCount` 交集。`Session.Enter` 同步调用期间仅放行指定层，`finally` 清空放行。进入原战斗画面，用原角色构筑，未改等级、首通或永久门槛。当前是普通试炼 1–3 层，不等同于章节节点、桥钟路线或四地区跳转。 |
| 设置等级 | 以当前等级表为限，归零本级经验，重建表内解锁，保留非等级标记；双预设都卸下超等级装备。当前正式表 1–10；镜像 1–90。 |
| 装备和材料 | 按真实物品表枚举，单批 1–9999。原 `TryCommitAtomic`、`CreateInstance`、`AddMaterial`，容量不足整批拒绝，发放不自动穿戴。 |
| 模拟掉落 | 每个种子新建独立 Lv.1 测试档，调用 `GrantRoomClear`，区分首通、重复；最多 1,000 次，展示合计。背包、经验和请求号不写回当前测试角色。暂未接章节领奖台账。 |
| 已发现 | 枚举 `outcomeKind=clue` 的 `outcomeValue`，原子切换 `world.discoveredEvents`。现有 `hidden.lamplighter` 一项；不代行完整救援，不动领奖、灯光、设施或任务。 |

合并后需要在独立开发 Player 亲测面板点击、字号和文本输入、进房与回镇、旧截图及烟测输出，再用独立发布 Player 核对没有入口。当前没有 Unity 场景、Player 打包或真人操作验收。
