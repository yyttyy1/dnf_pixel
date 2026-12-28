# 暮铃镇 · 伤害数字外观合流

2026-12-28 上海。以 `run-battle01/Project` 为构建父本，先读回 [第一版](../PolishJoin/progress.md) 与 [紧字距版](../PolishJoin02/progress.md) 的清单、差异与文件，再叠加下列互斥改稿。`join.py` 只接收约定路径，复用第一版的元数据、唯一 GUID、冻结父本校验及 Win64 Player 编译响应。新增 `.cs` 沿用所在目录的程序集。

| 组 | 文件职责 |
| --- | --- |
| [绘制](../PolishDigits03/overlay/Assets/Campaign/Runtime/Features/report) | `ArtDigits.cs`、`ArtDigitForms.cs` 及新脚本 meta。六套紧字距字形、受击和破势配色、商店预览。 |
| [接入](../PolishDigitHook/overlay/Assets/Campaign/Runtime/Features) | `CharacterView.cs`、`ReportHud.cs`。角色页直达与战斗读取当前外观。 |
| [档案](../PolishDigitSave/overlay/Assets/Campaign/Runtime/Progression) | `ProfileCodec.cs`、`DigitStyles.cs` 及新脚本 meta。存量 v7 角色解锁表、切换、礼包和事务。 |
| [商店](../PolishDigitUI/overlay/Assets/Campaign/Runtime/Features/Market) | `ShopHud.cs`、`DigitShopHud.cs` 及新脚本 meta。桂婆婆商店第四页、收藏预览、购买确认与结果。 |

## 首次联合预演

`python -B -X utf8 .agents/plans/p4/solo/PolishJoin03/join.py preview` 输出 `.agents/tmp/polish-join03/preview-rzhzoypb/`。268 份 C#，编译退出 0，`compile.log` 为空。`Project/` 仅含供隔离采集组预演的运行时源码、程序集描述和元数据；`runtime.sha256` 为完整源码树清单，`delta.sha256` 为相对于首版的 11 件改动。预演版本的 `SHA256SUMS` 摘要 `15f4ec8431a1c268ea1c9b41c75f71ac491c9ec5b3141d3c377cf6eeea43460f` 仅标识该次演练，不作构建依据。

构建组只读预检通过，核对程序集 72 个字形、6 套名称与 12 个相关调用。预演后仍需收取商店非战斗时的主题预览修订，并确认四组定稿。
