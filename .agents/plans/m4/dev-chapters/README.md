# M4 开发面板 · 四章跳关和首胜预览

本包是 `dev-panel` 在 `journey` 隔离树上的增量适配，不直接覆盖正式工程。先在项目根目录运行：

```powershell
python -B .agents/plans/m4/dev-chapters/verify.py
```

前置环境：Python 3.10+、Git、Node、PowerShell 7.4+，本地 Unity 2022.3.62f3 的 Roslyn 和 Windows Mono 开发/非开发引用程序集（路径可用 `--data <Editor/Data>` 指定），以及已有 `Builds/DuskTown/DnfPixelM3_Data/Managed/UnityEngine.UI.dll` 或 `Library/ScriptAssemblies/UnityEngine.UI.dll`。验证仅运行命令行测试和编译，不启动 Unity，无需外部服务。

## 隔离合编

使用原 `journey/verify.py` 的 `assemble(tree)`，再调用本包的 `install(tree)` 一次。后者检查 `.agents/plans/m4/<包>/run-*` 私有目录、链接和所需文件，取 `dev-panel/integration.patch` 的 `Adventure` 部分及 `DevSandbox.cs`、`M3DevPanel.cs` 原稿，替换旧三层入口与模拟器。**不要再套一遍旧 dev-panel 补丁。** 以脚本作为接入差分，遇到上游锚点失配时中断。

```python
from pathlib import Path
import runpy

m4 = Path('.agents/plans/m4').resolve()
# tree 是调用方在自己目录创建的空 run-* 私有目录。
stamp = runpy.run_path(str(m4 / 'journey/verify.py'))['assemble'](tree)
runpy.run_path(str(m4 / 'dev-chapters/assemble.py'))['install'](tree)
```

`install` 写副本 `Assets/Scripts/Progression/` 的 `ProgressionService.cs`、`AdventureSession.cs`、`DevSandbox.cs`、`ChapterPractice.cs`、`ChapterPreview.cs`、生成的 `DevLedger.cs`；`Adventure/` 的 `M3TownGame.cs`、`M3TownHud.cs`、`M3DevPanel.cs`。`DevLedger.cs` 按副本 `Planning/{ExperienceLedger,RouteC1,Region,Node}.csv` 生成，改表后重新组装。`Run.ps1`、`PracticeTests.cs`、`BattlePilot.cs` 仅作规则测试，不能复制到运行时。`verify.py` 在规则测试后补齐未包含的输入、音频等源码，再用真实参考程序集编译全部副本脚本。

## 开发 Player 操作和边界

- 仅在 `DEVELOPMENT_BUILD && !UNITY_EDITOR` 的暮铃镇右上角打开“开发工具 · 仅内存”，按节点 ID 与名称选择练习；C2–4 的 03、04 节点有 A/B 开关。C1 用标准战斗，不模拟修桥或敲钟。16 个普通战斗节点和分支共 22 种；机关、隐藏、交付与终局试炼不属于可跳转的战斗房。
- `ChapterBattle.Start` 使用实际角色构筑、技能与敌方 AI。`AdventureSession` 仅允许持有当前专属内存档的 `DevSandbox` 启动练习。练习消耗真实战斗事件，到 `RoomCleared` 停止，不走旧楼层或章节领奖。败北可重试；回镇清除练习模式和战斗锁。开发档、缓存和烟测边界沿用 [dev-panel](../dev-panel/README.md)，原有键位单独缓存，开发角色不接受外部存档路径。
- 每次预览以独立新角色和给定初始档种子开始，最多连续 100 次。前置经验、已付权益、战斗次数及选择按标准主线最低经验构造，不模拟一路打过的装备、材料、隐藏收益或满包；输入种子是角色种子，不是首章随机池内部派生种子。首章走 `ChapterClaims.OnCombat`，使用真实固定包、随机池与图纸；C2–4 走 `RegionalClaims.Submit`，固定包不随种子抽选。重复通关在同一样本再次提交，核对已领逻辑。合成 `RoomCleared` 只发往模拟用的临时样本，实战练习和玩家角色都不收到模拟事件。
- 测试对每个节点都另取真实 `RoomCleared` 驱动独立样本，对比预览；测试角色是 Lv.90，结果不能用于平衡或通关时长。HUD 仍用现有暮铃镇和战斗视图，未扩展后三章专用场景、动效或教学提示。未运行 Unity、未打包 Player、未人工验收界面。
