# 暮铃镇 · GM 窗口（M4 独立离线模拟）

双击 [index.html](index.html) 即可使用。仅需这一个文件。输入框外按 `1–5` 切页，`/` 搜索，`↑ ↓` 选择，`Enter` 发起操作；确认框默认取消，按 `Tab` 后回车确认，`Esc` 取消或退出预览。可直接用鼠标。仅内存，刷新清空，未连接游戏、网络或存档。

- 搜索 `C2-03` → 选 B 低轨泵房 → 跳关预览 → 确认 → 回镇。四章 16 个战斗节点，共 22 个练习组合。后三章 03、04 有 A/B。首章只取标准线；桥钟、交付、隐藏与终局不作练习房。仅切换模拟位置，无实战、领奖或进度变化。
- 1–90 级预览基础属性和技能解锁。20 件装备、11 种材料，单次 1–9999；初始旧制短剑占 24 格中的 1 格，材料单独堆叠。确认后整批生效，失败或取消不改角色。无穿戴、战斗预设、强化、任务或真实结算。四个发现标记只体现本页状态，不解锁任务、发奖或改灯景。
- 掉落输入有符号 64 位初始角色种子，连续 1–100 次。首章按标准线前序战斗数派生种子，复现 SplitMix64 和单精度加权抽取，后三章固定包。含首胜经验与图纸，重复通关按已领显示无掉落。网页仅计算合计，不执行 C# 的存档、背包或防重发事务。

数据由 [snapshot.py](snapshot.py) 从 [20:15:34 副本](../play-world-join/progress.md) 的 `Assets/Data/CombatConfig.json`、`Scripts/Adventure/CampaignTables.cs`、`Scripts/Progression/ProfileModels.cs` 提取，地区名、首章等级段等来自 `data-bridge/candidate/Planning`。规则参照 [dev-panel](../dev-panel/README.md) 和 [dev-chapters](../dev-chapters/README.md)。独立网页未接入 Unity，不随正式包分发。美术只作工具页示意。

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。根目录运行 `python -B .agents/plans/m4/gm-window/snapshot.py --check` 核对内嵌快照，去掉 `--check` 可从本地上游刷新。`node .agents/plans/m4/gm-window/smoke.cjs` 需要 Playwright 和 Edge；真实浏览器、自动化键鼠，非人工体验验收。

复验均通过：[日志](../../../tmp/m4-gm-window/results.txt)。离线 `file://` 验证搜索、筛选、确认和取消、回镇、等级、满包整批拒绝、材料、发现、重置与刷新。22 组首胜逐项比对 [C# 既有结果](../dev-chapters/results.txt)，另验 22 组重复、64 位端点与越界。首关从 411 连续 100 次得到短刃 62、轻履 25、护符 13，复跑一致。未发现外部请求、脚本错误或测试拦截的存储写入。

截图：[首页](../../../tmp/m4-gm-window/home.png) · [分支](../../../tmp/m4-gm-window/fork.png) · [物品](../../../tmp/m4-gm-window/items.png) · [满包](../../../tmp/m4-gm-window/refused.png) · [模拟](../../../tmp/m4-gm-window/drops.png) · [窄屏](../../../tmp/m4-gm-window/narrow.png)。首页文件 SHA-256 `63779F2118B63400BB9EE2948CD0D3EE9488620EDC4281EB184FEF41F678FCAE`。

只写本目录与 `.agents/tmp/m4-gm-window/`，未提交。未改原工程、档案、时钟、旧包或上游。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界在本文件交接，共享记录由协调组维护。
