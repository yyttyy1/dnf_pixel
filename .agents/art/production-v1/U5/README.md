# U5.1 · 铃庭键盘｜原尺寸静态样稿 · 待审

2026-12-25 · 上海约 13:41–13:56，约 15 分钟。根目录 `D:/dnf`，`master` 基线 `ffbfc53`，只写 `U5/`。依赖 [U1.1 契约](../U1/CONTRACT.md) 与 [ui.json](../U1/ui.json)。界面设计和离线测量已完成；未改 Unity、配置或用户键位，无游戏交互或实机验收结论。

| 画面 | 1280×720 | 1024×768（4:3） | 800×450 |
|---|---|---|---|
| 默认键 | [原尺寸](checks/default-1280x720.png) | [居中](checks/default-1024x768.png) | [小窗](checks/default-800x450.png) |
| 重绑长键名 | [原尺寸](checks/rebound-1280x720.png) | [居中](checks/rebound-1024x768.png) | [小窗](checks/rebound-800x450.png) |
| 录入等待 | [原尺寸](checks/waiting-1280x720.png) | [居中](checks/waiting-1024x768.png) | [小窗](checks/waiting-800x450.png) |
| 冲突确认 | [原尺寸](checks/conflict-1280x720.png) | [居中](checks/conflict-1024x768.png) | [小窗](checks/conflict-800x450.png) |
| 覆盖后写入失败 | [原尺寸](checks/write-failed-1280x720.png) | [居中](checks/write-failed-1024x768.png) | [小窗](checks/write-failed-800x450.png) |
| M3 暂停 | [默认](checks/pause-m3-default-1280x720.png) | [重绑](checks/pause-m3-rebound-1024x768.png) | [重绑](checks/pause-m3-rebound-800x450.png) |

**动作与分支。** 左列向上、向下、向左、向右、普通攻击、跳跃、追斩；右列破势、回风守、拾取 / 交互、暂停、重练当前房、音效开关、快速保存。按照 `InputActionCatalog.All` 的 `Listed` 顺序生成 14 行，名称取 `InputKeyCatalog.DisplayName`。F/G/H、1–6 只有说明与[保留提示](checks/reserved-1280x720.png)，没有空槽、按钮或焦点。长键名演示表在 [catalog.py](source/catalog.py)，不读取用户个人档。

重练当前房由左Ctrl 录入右Shift，与拾取 / 交互冲突。橙色键帽标出已占用键，当前焦点为取消。仅保留交换、覆盖、取消三个点击区。比较[交换](checks/swapped-1280x720.png)、[覆盖](checks/overwritten-1280x720.png)、[取消](checks/cancelled-1280x720.png)。覆盖后原动作仍可重新录入，“未绑定”采用深槽非禁用锁。录入及冲突时 Esc 只取消，平时 Esc 关闭设置，即使暂停已改成右Ctrl。常态副标题加“录入时”消除歧义。点击[恢复 DNF 默认](checks/restored-1280x720.png)直接重置并保存，不加确认；[恢复写盘失败](checks/restore-failed-1280x720.png)依然显示本局默认键。失败原因按 `SafeReason` 取 `UnauthorizedAccessException` 作为静态长例，不制造真实磁盘错误。

**暂停与确认。** [修习](checks/pause-training-1280x720.png)、[M1](checks/pause-combat-1280x720.png)保留原暂停入口；[M2](checks/pause-m2-1280x720.png)内置设置，M3 入口留在右上。继续使用当前暂停键；没有凭空增加继续按钮。M2 城镇的删档确认按存档区单独试排：[首次](checks/confirm-first-1280x720.png) → [再次点击](checks/confirm-armed-1280x720.png)，原逻辑是同一按钮变文案。独立[状态对照](checks/controls-1280x720.png)含悬停、焦点、按下、禁用和危险，禁用示例不进入实际菜单。完整发布菜单交 L3。

**图层与复用。** [像素源](source/art.py) → [13 件透明单图](png/)（[4 倍检查](checks/pixels-4x.png)）。原创键盘徽章 24²，四类动作及沙漏、成功、警告、交换、暂停 9 件 16²；录入、占用、未绑定三种键帽源 11²，四边保留 5 px。普通键帽、面板、按钮、锁、选标、焦点和指针复用 U1。源像素×2，最近邻；文字按窗口独立栅格化。设计坐标左上，面板 (120,44,1040,632)，按钮 476×44，两列起点 x=152/652，y=150 起步距 54；键帽 128×32 独立靠右，焦点外扩 4。冲突框 (300,184,680,352) 加高容纳按键归属。暂停与确认框为相应局部菜单试排。完整 [screens.py](source/screens.py) 输出 [19 份无文字透明图及布局](layers/)，每页 JSON 记录点击区、焦点、贴片、文字框和墨迹。`controls.rect`、`text.box/ink` 为左上右下，右下不含；`parts` 为名称、x/y、宽/高，null 按原图×2。冲突页底部遮罩仅合成到检查图，接入时单独阻断下层输入。

**复验。** 工程根执行 `python -B .agents/art/production-v1/U5/source/build.py`；仅重建本包。读取 U1 的 `source/kit.py`、`proof.py`、`audit.py`，不执行 U1 的导出。详见 [检查脚本](source/build.py) 和 [结果及输入输出 SHA-256](checks/report.json)。三窗 19×3=57 页，前景文字 1,755 段无相交或越界；243 种字符在两种系统字重均无缺字。14 个录入提示、80 个键名及未绑定均测宽；最宽“左Shift”依次 54/108、43/86、33/68 px，最宽提示“拾取 / 交互”依次 550/890、448/712、349/556 px。4:3 视口 1024×576，纵向居中偏移 96。27 组键帽九切四角及中心 Alpha、每页点击区互斥、焦点数量与间距检查通过。已目视原尺寸录入/冲突/写盘失败、默认与重绑小窗、暂停、删档确认、保留提示和透明底。800×450 小字约 10 px，仅为压力试排；非整数倍装饰会有像素宽度差异。Unity 真实字体、异常原因超长换行、焦点切换、点击、底层事件及真机操作仍待主会话验证。

**来源。** 提示摘录：按 `docs/美术并行排期与提示词-v1.md` U5，贴合现有菜单，交默认键和重绑长键名，预留不占位。依据 `docs/输入方式与改键.md`、`Assets/Scripts/Input/`、`Adventure/` 的 M2/M3/CombatSlice HUD 和 `Training/TrainingHud.cs`。沿用 pixelcore `formats` §7：场景暗幕、靛蓝面板、铜角与水青标识、动态文字分层。美术为手排原创像素阵列；离线样张背景只读项目 `production-a/assembly/variants/initial.png` 和 `Assets/Art/World/DuskTown/battle_mountain.png`。未引入第三方图像。系统 Microsoft YaHei 普通/粗体仅本机排版，不附字体或字库，许可边界见 [U1 记录](../U1/README.md)。Python 3.13.2、Pillow 13.0.0，无安装、外部生图或新增支出。
