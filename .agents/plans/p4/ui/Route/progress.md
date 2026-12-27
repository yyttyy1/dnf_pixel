# Route · 2026-12-27

J34 `a75543b2…` → WinSword/Entry → `Route.patch` → `Runtime/StreetRoute*.cs` 放入 `Assets/Campaign/Runtime/Features/Market/` → Journal → Hub。Hub 自动安装。由 `CampaignHud` 街区图与 `JournalHud.JournalStreet` 共享 `StreetRoute`，沿原 `GuidePath` 的两张 1536×864 通行图寻路；终点为可互动的脚点，画线不直连楼心，覆盖角色的点跳过。街图冻结时仍能判断到达。`CampaignTown.OpenSite` 仅在手动锁定分支或补打后高亮对应选项；白石坡绕回横路，南街阵接原候钟埠逐像素路线。仅玩家输入能移动、进门和确认。

- [输入](inputs.sha256) 两轮一致。`python -B .agents/plans/p4/ui/Route/verify.py --compile` 以正式编译定义和原键盘适配器合编四程序集，1/223/49/10 个源文件，只有上游未使用字段警告。见 `.agents/tmp/p4-ui-route/replay-mjdnaoxr/offline/`。
- 同命令不加参数运行[回放](results.txt)，目录 `.agents/tmp/p4-ui-route/replay-q5nt9e5u/`。21,713 项通过：剑士普通/桥/钟，三章各 A/B 及途中改道默认光标，13 地点两掩码逐步移动，四传闻、白石坡、终局传送取消/加载失败/重试、四角回响门、双钟院入退、不可达和角色避让。复用 P73 合成档及通关事件，终局完成标记用夹具；回放替换绘图控件、资源读取和设备长按输入。未运行 Unity/Player、真人键鼠或真实战斗。
- 回退用 Hub `--undo`；单独拆包先逆 Journal 再逆 `Route.patch`（`git apply --no-index --reverse`），移除新增脚本及对应 meta。逆补丁已在临时副本逐文件核回 Entry。TownSwitch 沿用相同遮挡和通行图，五风格资源冻结后使用 `--styles` 核验联编。

只在本包、Journal 及私有临时目录写入。token 用量或压缩阈值不可读取，无法精确判断 90%。
