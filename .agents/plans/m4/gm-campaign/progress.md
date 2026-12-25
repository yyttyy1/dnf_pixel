# M4 Campaign · 开发版 GM 窗口

2026-12-25 上海 22:46，`D:/dnf`，`master` @ `ffbfc53`。运行代码冻结，已交独立构建组与发布核验组。此包只写本目录和 `.agents/tmp/m4-gm-campaign/`，未启动 Unity、未读写个人档、未改正式工程/资产/表/时钟/旧包、未提交。

**入口**：Development Player 在暮铃镇街上点左上角「GM 窗口 · 临时角色」。选择上一/下一战斗节点，二至四章的第 3、4 房可点 A/B 切换。预览填起始种子与 1–100 次，首胜或重复通关。可设置 1–90 级、发放 1–9999 个物品、切换四个发现标记、重置角色。改动与进房先核对再点「确认执行」；当前暂停键取消或返回，若暂停绑到数字或编辑键，在输入页用「返回街上」。窗口打开时阻断移动、交互、暂停菜单、技能与攻击，失焦撤销待确认动作，出窗口等按键释放。跳关是当前构筑的独立练习，胜负均不结算，原路重试或回镇。正常南门走原结算，背包已满可重试，或二次确认放弃整个测试角色从头开始。

- [安装器](install.py) 只允许指定 GM 临时工程；`--stage` 只复制 [20:15:34 基线](../play-world-join/progress.md) 副本 `Assets/Packages/ProjectSettings` 三目录，要求 Project 不存在。仅用 `#if DEVELOPMENT_BUILD && !UNITY_EDITOR` 包住全部差异。修改 `Campaign`、`M4Game`、`CampaignHud`、`ProgressionService`、`InputRouter` 五处；新增 [CampaignGm](CampaignGm.cs)、[GmPreview](GmPreview.cs)、[GmHud](GmHud.cs)。测试源码不进工程。沿用前版 Editor 构建保护，本安装器不发起构建；构建组另行指定独立路径与 `BuildOptions.Development`。
- 参考 `dev-panel` 与 `dev-chapters`，直接用 CampaignTables、ChapterBattle、ChapterClaims 和 RegionalClaims。临时角色的进度与改键只在此进程内，重置重建角色、控制器、地图成功后才替换。降级清空技能栏、双预设 12 槽复核。发现标记仅改 `discoveredEvents`，不等于救援结算或改灯。预览的前置权益、标准路线与事件是独立样本夹具，未回放整条前置剧情；首章仅标准线，终局试炼和非战斗节点不作跳转目标。

从仓库根目录运行：

```powershell
python -B -X utf8 .agents/plans/m4/gm-campaign/verify.py
```

或仅安装到新的隔离副本（`run-example` 换成未用的 `run-*` 名）：

```powershell
python -B -X utf8 .agents/plans/m4/gm-campaign/install.py --stage --project .agents/tmp/m4-gm-campaign/run-example/Project
```

**已实测**：[最终副本](../../../tmp/m4-gm-campaign/run-c7cd9229d0/Project/) 复制 317 文件，Unity 2022.3.62f3 Roslyn 全部运行时 C# 开发符号编译通过，仅三项旧地图序列化字段 CS0169。`GmHud.cs` SHA-256 `664b5a1f36ff528ecac845c98d77e397a9e549be7987efc16c95ccf565157292`；`CampaignGm.cs` `a064d420493abc5bed42ab1c7d436e90a1134f42e7b3aa238b61e41cd1d5c713`。

- [规则回放](GmProbe.cs)：16 节点 22 战全部胜利，逐战真实通关信号的独立结算与模拟一致，重复领取零掉落，编码后的在玩档未变。C2-03 B 线另验失败重试与回镇。首房种子 411 起 100 个样本两轮一致：6,000 经验、600 矿、500 木、100 绳、13 护符、62 短刃、25 轻履。越界、分支错误、跨会话、背包容量、降级卸肩甲与技能均验过。
- [界面回放](UiProbe.cs.in)：调用实际 `Update`、城镇入口、失焦回调和 GM 窗口，六项操作、改绑暂停、取消、输入释放、按键设置/站点/战斗互斥、重置后南门正常进房通过。普通首胜满包结算阻塞、取消丢弃、缺失地图掩模时保留旧档、重试重建新角色通过。键鼠、渲染、声音为替身，无真人可读性、手感或实机验收结论。非开发符号矩阵、Win64 打包与启动由对应组独立报告。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本文件交接，共享记录由协调组维护。
