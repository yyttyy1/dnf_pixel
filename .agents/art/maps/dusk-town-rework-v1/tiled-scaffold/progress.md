# 2026-12-25 · 暮铃镇 Tiled 脚手架复核

**脚手架检查完成，概念未选、正式美术未制作。** 原记录“Selected layout: A”不代表用户决定。沿用已有环街测试格；`conceptApproved=false`、`selectedConcept=null`。仅修改此目录，无运行时接入或 Git 提交。

- 旧稿曾在相邻 CSV 行间缺少逗号，首层只读到 3,556 格。现有源保留连贯逗号与原美术格。逐层实测见[报告](layout-report.md)。
- 修复对象层：补齐裂墙、未修桥的条件障碍及二者各自的 7 px 外扩；更正西岸南北名称、HUD 上下方向、提示区位置和宽度，新增脚底边界。默认隐藏对象和状态层。外部建筑集按蓝图改为 `tilesets/buildings.tsx → ../tiles/landmarks.png`，四张占位 PNG 字节未改。
- 实际 GUI：`C:/Program Files/Tiled/tiled.exe` 打开修订后的源 TMX。按本次启动进程的 PID 枚举到启用的 `DuskTown.tmx - Tiled` Qt 主窗口，未见阻塞对话框；关闭该窗口后退出码 0。未做手工编辑保存试验。
- 实际 CLI：`tiled.exe --export-map json` 读回 1.12.2，22 层均有 3,600 格，79,200 个 GID 与 XML 逐项相同。5 个对象层共 38 项。4 个 TSX 和 4 张 64×64 RGBA 均可解析。
- 从 `(320,110)` 做 1 px 四邻连通检查，断桥/修桥分别可达 71,862 / 74,894 点，救援前两态九个交互均可触发。断桥、钟楼最近游戏站位为 `(124,112)`、`(586,196)`。建筑占位格与通路交叠 6,472 个采样点，见[定位图](layout-guide.png)红区，选稿后需核对仓库附近及西岸桥面。
- `tmxrasterizer.exe` 复导原件和迁移副本，8/8 图 RGBA 字节相同；临时副本 7/7 单层标记隔离验证通过。真实 `14–21` 仍为空，七张透明导出不可用作正式资产，`landmarks.png` 与 `props.png` 仍无 Alpha=0 透明区。
- `python -B .agents/art/maps/dusk-town-rework-v1/tiled-scaffold/check_scaffold.py --record` 与默认命令均返回 `PASS scaffold checks`、退出码 0。检查报告、定位图、14 个文件的 SHA-256 摘要已更新并读回。命令见 [README](README.md)。

待用户选择构图后再按制作蓝图重排与作画。当前未进行 Unity、游戏回归或手感验收。token 用量或压缩阈值不可读取，无法精确判断 90%；本子任务仅在授权目录留交接，由主会话合并阶段记录。
