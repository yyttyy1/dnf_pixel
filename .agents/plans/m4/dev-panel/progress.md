# M4 §6.3 开发面板 · 隔离候选完成

2026-12-25，`D:\dnf`，`master` / `ffbfc53`。只写 `.agents/plans/m4/dev-panel/`。未改正式工程、其他包或玩家档，未启动 Unity、未提交。接入差分、路径变化与复现命令见 [README.md](README.md)，实跑输出摘录见 [results.txt](results.txt)。

- `DevSandbox.cs` + `M3DevPanel.cs` 提供城镇面板和真实服务适配；`integration.patch` 已过 `git apply --check`。`verify.py` 只在本包临时副本应用差分，`Run-Tests.ps1` 和 `DevSandboxTests.cs` 验证真实规则。
- 本机 Windows Mono 引用程序集 + Roslyn 完整编译：开发 206,848 字节，7/7 面板标记；发布 194,560 字节，0/7；仅 `DEBUG` 194,560 字节，0/7；`UNITY_EDITOR + DEVELOPMENT_BUILD` 198,144 字节，0/7。开发同程序集调用 `DevSandbox` 构造器成功，发布相同调用被 `CS0426` 拒绝。另查三条旧 M3 诊断参数，发布与 `DEBUG` 均无。原 `TrainingGame` 序列化字段 CS0649 和 `M2AdventureHud.recipeScroll` CS0169 有既有警告。编辑器一组只测符号条件，非 Unity 编辑器运行。
- 正式 10 级数据及只读 `../integration/run-5tln3_wn` 90 级镜像规则均通过：真实跳转 1/2/3 层并推进战斗，战斗内编辑拒绝、离房门槛恢复，升降级与双预设卸装、物品数量及容量、整批回滚、发现标记往返、模拟不污染内存档或重开档。种子 411 起，首层 1,000 次首通重复实跑一致：60,000 XP、矿石 3,000、铜丝绳 1,000、短刃 620、轻履 232、护符 148；重复通关 20 次均无掉落。
- 未实现四地区和章节节点跳转、章节掉落/领奖、未配置事件及完整救援状态回放。开发版为纯内存档；旧烟测改查缓存且不再证明磁盘重载。未做 Unity 打包、场景或人工 UI 验收。主会话合并时需同步调整旧烟测命令及另验磁盘持久化。

token 用量或压缩阈值不可读取，无法精确判断 90%；按独占目录约束由主会话统一归档。
