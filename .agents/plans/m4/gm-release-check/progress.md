# M4 · GM 开发版开关与临时角色隔离

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。针对 [gm-campaign](../gm-campaign/) 安装到 [play-world-join](../play-world-join/progress.md) 的副本，**8 种编译条件通过，开发规则重放时磁盘访问尝试为 0；实产 Win64 开发包 DLL 的 GM 入口、六项命令和内存存储接线通过检查**。仅离线编译、重放和读取程序集，未启动 Unity 或 Player；未改正式工程、旧包、GM 接线、个人档案或共享记录，未提交。

从项目根目录复验（Python 3.10+、PowerShell 7.4+、Unity 2022.3.62f3 随附 Roslyn、Cecil、Windows Mono 和编辑器引用程序集；可传 `--data <Editor/Data>`）：

```powershell
python -B -X utf8 .agents/plans/m4/gm-release-check/verify.py --self-test
python -B -X utf8 .agents/plans/m4/gm-release-check/verify.py
python -B -X utf8 .agents/plans/m4/gm-release-check/verify.py --project .agents/tmp/m4-gm-build/Project --player .agents/tmp/m4-gm-build/Player/Campaign_Data/Managed/Assembly-CSharp.dll
```

[verify.py](verify.py) 校验 `m4-play-world-join/inputs.json` 和现有 Player 的程序集 SHA-256，取清单中的 C# 与 `CombatConfig.json`，在 `.agents/tmp/m4-gm-release-check/run-*/` 建独立基线和候选，默认只给候选副本调用上游 `install.py`。可传 `--project .agents/tmp/<独立副本>/Project` 只读已有候选，可另传 `--player .agents/tmp/<独立副本>/Player/Campaign_Data/Managed/Assembly-CSharp.dll` 对已构建开发包做 IL 复查。每次输出独立 `results.log`、`sources.json`、编译参数及日志；非零退出即失败。复验依赖本机留存的上述 M4 临时基线。

## 结果与证据

- [实产 Win64 开发包核查](../../../tmp/m4-gm-release-check/run-utmhowno/results.log)：只读构建组提供的 `m4-gm-build`。构建脚本 `BuildOptions.Development`，`Player/Campaign_Data/Managed/Assembly-CSharp.dll` SHA-256 `338314365751a9db96296f70bf2382606dd47eba0e9be2c6ed0b639f75a5a055`；实产程序集的调用与六项命令检查通过。[打包树 70 文件清单](../../../tmp/m4-gm-release-check/run-utmhowno/sources.json) 与下列冻结树完全一致，再跑矩阵和带拦截器的规则重放均通过。
- [冻结版结果](../../../tmp/m4-gm-release-check/run-a_6l5l51/results.log) · [70 份运行时代码 SHA-256](../../../tmp/m4-gm-release-check/run-a_6l5l51/sources.json)，清单 `c624d7764f3315ffee56455e586e73681bb115c93c387d983b234cfd7cfbe883`。用 `--project .agents/tmp/m4-gm-campaign/run-c7cd9229d0/Project` 只读校验，`GmHud.cs` 为 `664b5a1f…`、`CampaignGm.cs` 为 `a064d420…`。按 `DEVELOPMENT_BUILD / UNITY_EDITOR / DEBUG` 的顺序，`000, 001, 010, 011, 110, 111` 各与相同条件下未安装 GM 的基线 DLL **逐字节一致**，SHA-256 `179a9db17a542471038028d5f28a8002b660c697b3e5e962f2fe596b1bc3f911`。这包含仅 DEBUG 和编辑器同时定义开发宏的情形。`100, 101` 同为 `d9ccf7483521f6ad871a4f3dfb3986428dfd61b35face927f4c406c571bb5291`。仅基线已有的 3 项旧地图字段 CS0169。
- [Inspect.cs](Inspect.cs) 通过 Cecil 读取实际元数据和指令。旧 Player `Assembly-CSharp.dll`（`71a5e1ba…`）和基线编译均保留磁盘角色、无 GM 接线。两个开发组合检查 `Awake → CampaignGm`、`Campaign → GmMemoryStore`、`TownHud → OpenGm`、`Update → GmFrame`、`OnGUI → DrawGm`、绘制动作与六项 GM 方法引用，检查启动路径和直接磁盘调用。[早期空按钮表 DLL 被新版检查器拒绝](../../../tmp/m4-gm-release-check/run-vyox_1g9/rejected-placeholder.log)。
- [inspect.ps1](inspect.ps1) 与 [MemoryProbe.cs](MemoryProbe.cs) 以真实开发规则和配置联编，在额外测试 DLL 内将 36 处文件、存储构造和外部路径等调用改接计数并抛错的探针。覆盖显式传旧式存档路径、两份独立角色、升 90 级、发装备和材料、发现标记、主动保存与克隆重读、首章与第四章预览、跳关再回镇、战斗中拒绝丢弃、删除、重建失败保留原角色、重建成功及临时键位保存；没有触发拦截。仅在本次私有目录合成 `save.json`、`.bak`、`.tmp`、`input.json` 四个哨兵，前后数量与哈希一致。
- [自测结果](../../../tmp/m4-gm-release-check/run-qail7xc3/results.log)：仅在 DEBUG 或编辑器编入的匿名无关方法会破坏字节对比，正常发布无差异。[Fault.cs](Fault.cs) 对假档执行存在性检查、读取、写入和磁盘存储器构造，四次均被拦截，即使调用方吞掉异常也会计数。

只覆盖所列运行时脚本、符号、托管调用及重放路径。未验证启动、界面点击、图形渲染、整个进程的系统 I/O 或真人操作。上游改动后需对待交付版本复跑；`--player` 只检查提供的 DLL，不能证明二进制与源码逐字节对应。token 用量或压缩阈值不可读取，无法精确判断 90%；按本任务独占目录在此交接。
