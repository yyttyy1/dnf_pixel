# J01 · 白石坡首趟 · 交 J07 合流

2026-12-26 上海，D:/dnf，`master` / `0ae590c`。J01 仅写本包；未改根工程、其他包、真实玩家档或 Git 历史。原始输入 `.agents/tmp/p4-baseline-1226/source.zip`，`sources.sha256` 摘要 `462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8`，检查所取 126 个条目逐项匹配。

## 合流方式

1. 在独占候选的工程根应用 [integration.patch](integration.patch) 局部差分。补丁使用 `a/Assets`、`b/Assets` 路径，基线试过 `git apply`。如父级 HUD 已改，按下面的钩子手合；不要整文件覆盖。
2. 把 `Runtime/*.cs` 复制到 `Assets/Campaign/Runtime/Features/j01/`，`Resources/P4/j01/markers.png` 复制到 `Assets/Resources/P4/j01/`，沿用 P4 导入规则。图集 144×48 RGBA，每格 48×48，木牌／残灯／白石；[手绘像素源](Art/markers.py) 可用 Pillow 复原。背景 `P4/monsters/field`、巡山偶 `P4/beast1/watcher_guard`、主角 `TownCanvas` 来自已核基线。测试与 Art 目录不进工程。
3. `Campaign.OfferFirstRoom` 根据真实 `C1-01` ID 记本次选项位置。`CampaignTown.PickSiteRow` 在 `EndSite()` 前拦南门选项，鼠标及键盘都经此方法。`WorldDriver` 改为 partial，前场独占单次 Poll；`Sync` 以战斗或前场为离镇，返镇回原南门出生点。`Campaign.Trail.Active` 时拦截镇内选项、快捷页、直接 Confirm。正门 UI 外的旧离线战斗回放仍可在镇内直接 `Campaign.Confirm()`。手选源码联编须额外带 `Features/j01/WhiteStoneTrail.cs`。新加界面不可直接调 `Options[i].go()` 发起玩家出战。
4. `CampaignHud.OnGUI` 先按 `Trail.Active` 选 `DrawTrailWorld` 或原镇景，设置/暂停之后、战斗/镇内 HUD 之前调用 `DrawTrailHud` 并返回；`TownHud` 下栏 `DrawGateLead` 与目标文案保留。`GuideHud` 抽出 `UpdateGuidePath` 复用真实掩码与 GuidePath，`TownCanvas` 抽出 `DrawWalker` 共用已装备外观。`SettingsHud.PausePick` 复用默认取消的二次确认。`AdventureSession.LeaveDungeon` 拒绝丢弃待结算记录，已离场后断开战斗引用、清空事件和敲钟状态。

## 复验

在仓库根运行 `python -X utf8 .agents/plans/p4/next/J01/Checks/run.py`。需要 PowerShell 7.4+、Git，编译引用默认 `D:/Unity/2022.3.62f3/Editor/Data`，可用 `--unity-data` 指定；无本地引用可加 `--rules-only`。每轮只在忽略的包内 `tmp/case-*` 生成副本与合成档。运行测试驱动只编入探针，玩家端没有自动移动、攻击或代交付。

本次 `case-u99mswlj`，默认 `Z / →` 与途中改为 `Q / T` 均通过。用真实两张掩码验指南，`WorldDriver.Frame` 驱动按键；从补丁后源码提取 `TouchSite`、点击选项及白石回调、`PausePick` 做无画布回放。覆盖路牌取消、原地不动、上坡读灯与断路、失焦阻塞与暂停冻结、走离白石确认无效、南界木牌未战回镇、鼠标回调进场、接战与攻击同帧无出招、取消撤退和再次确认撤退。前两趟内存档、主档与备份一致，首胜计数 0；第三趟原 `C1-01` 实战，锁 `.tmp` 阻断结算时禁止撤退，解锁重试后重载首胜 1、`bell_cord` 1、下项交巡山记录。资源尺寸通过；离线拼图检查了标签遮挡。

Unity 2022.3.62f3 的 Roslyn C#9 + .NET Standard 2.1 引用编译通过，原 `M4Game` 三个未用字段警告。只读基线缺 `ShowBoss1` 声明、`TickAtlas`、`ReloadRoster`，仅编译检查生成三处测试桩；正式接入需沿用主会话真实实现。未启动 Unity 或 Player，未验证实机焦点、物理鼠标命中、画面、听感及真人找路，须 J07 重编合入版、J08 同版真人走三路。此处结果只代表 J01 隔离候选。

## 回退与指纹

独占候选尚无交叉修改时 `git apply -R` 回退同一补丁，撤回两个新增 C# 与图集及对应新 meta。若已合并其他改动，按上述钩子逐块反向恢复。无存档新字段，无交付或材料迁移。交付文件 SHA-256 依次如下（原始字节）：

```text
f4a0976856ec6a8d721075dc17fd5054445a1f646136432cb27779e0dcb61208  integration.patch
47078f8a36afdd2234e56a0a5263bd303da345d95b1cdd5ff62e28a9d78d1384  Runtime/WhiteStoneHud.cs
4b272e65e7122534d8482f8bc934258a4db7819dd30ecc91242a58882a6bd6ea  Runtime/WhiteStoneTrail.cs
28294fc66a2e601efd7fb7bc49caf1fb57e9184b9b1a32885675ccd2079aa45e  Resources/P4/j01/markers.png
```

上述四行（UTF-8、LF，含末换行）摘要 `b5e6acf00b960ab81a931a819a8564aac9d76ee91c70e1adaa762726388590ac`。token 用量或压缩阈值不可读取，无法精确判断 90%。按本轮唯一写区在此交接，由主会话汇总共享记录。
