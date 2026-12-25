# M4 暮铃镇九站 · 六包版逻辑候选

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。仅本目录和 `.agents/tmp/m4-play-town-actions/`。已交 [Campaign 部分类与输入适配器](CampaignTown.cs.in)、[守卫安装器](apply.py)、[复跑入口](verify.py)、[离线加载](verify.ps1)、[控制与存档探针](TownProbe.cs)。未启动 Unity 或 Player，未改工程、旧包、玩家档、规则、数值时钟、地图、回执或其他组，未提交。接线与构建归 `play-world-join`。

## 安装

只读 [19:42:55 六包版](../play-build-next/progress.md) 的 `inputs.json`，SHA-256 `a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd`。每个运行脚本和 CombatConfig 按清单校验后复制，不需要重新装前六项。唯一汇合组的全新目录须为 `.agents/tmp/m4-play-world-join/Project/Assets/Scripts`；本组自测只接受 `.agents/tmp/m4-play-town-actions/run-<32位小写十六进制>/Project/Assets/Scripts`。在 `Library`、`Temp`、`Player`、`CampaignProfile` 生成之前调用一次：

```python
runpy.run_path(str(m4 / 'play-town-actions/apply.py'))['install'](project / 'Assets/Scripts')
```

只改 `Adventure/Campaign.cs`（SHA-256 `91e44c97dfc46f3226f5df2cd53dd0ec094406a4564660b5d0173052efd19604` → `9ce1e266c9f91b2bb818650389245af6d463dd7850c91ec2024ae8a54bff46b6`），新增 `Adventure/CampaignTown.cs`（`e510855641aa8b5351ce3cccb30e6f50b29a07393264bb9079ff8aebf493244d`）。两处清空 `Options` 同步清索引和临时菜单；六处生成选项前按站点登记实际位置，复用原始回调。安装核对完整哈希和每处锚点次数。运行时不按中文标题猜权限，不存第二套进度。若从头重建，使用清单中的原始换行。**旧九组验证脚本显式枚举 Adventure 文件，汇合组复跑需把 `CampaignTown` 加入自己的加载列表**；旧 `tabs` HUD 探针也需按新分流调整。本包测试脚本、按键替身与 `BattlePilot` 均不得装入 Assets。

## 接线顺序

1. 在 `M4Game` 初始化原 `game / controls / keys` 后建 `new TownInput(game, controls, keys)`，下称 `input`。保留原 `controls.ToggleSound`、`bindings.Opened += controls.Flush` 和失焦处理。`Update` 用下列逻辑替代原 `tab == 0` 输入分支。每帧只从这里进一次，不再并行 `keys.Poll` 或 `controls.Frame`。`blocked` 指改键层、窗口失焦等外层拦截，**不包括** `SiteTab`、`SiteMenu`、暂停或战斗。后者由适配器判定；Pending 只走原 `game.Confirm()` 重试，正常房间、练习和暂停仍由原控制器处理。

```csharp
var visual = game.TownVisualState;
nav.Move(0, 0, visual.BridgeOpen, blocked || !input.CanWalk);
string near = nav.Nearby(visual.ClueHidden);
bool walk = input.Frame(elapsedMs, blocked, near, out int dx, out int dy);
visual = game.TownVisualState; // 结算、修复或休整后重取
// walk 才把 dx/dy 转成导航组约定的本帧位移；false 时冻结脚点和动作，不沿用上一帧位移。
// nav.Move(deltaX, deltaY, visual.BridgeOpen, !walk)；按移动结果刷新镜头、姿势及最近站点。
```

2. 战斗、结算和暂停照原 HUD 优先级。镇内步行时只显示 `keys.KeyLabel(Interact)` + `game.SitePrompt(near)` 等必要提示。`game.OpenSite(id)` 仅以导航返回的当前 ID 调用；交互按键已在 `Frame` 调用，勿重复。菜单关闭、回镇当帧不再移动或开站。`game.SiteMenu` 为真时按 `game.SiteCount`、`game.SiteIndex`、`game.SiteRow(i).title / .hint` 绘制。`game.SiteRoutes` 时复用原 `TownPage / TownPages / TurnTownPage / Campaign.TownRows`；其他弹窗从第 0 行开始。按钮调用 `game.PickSiteRow(i); controls.Flush();` 并立即返回，外层刷新面板和 `DrawStage()`。返回调用 `game.CloseSite(); controls.Flush();`，勿直接取 `Options[i].go`。方向键与确认同时按下只确认旧焦点，不会把默认取消切成同帧扣料。

3. `game.SiteTab` 是面板请求。**改变时**清 `page = 0`，1/2/3 同步到现有 `tab`，4 调原 `OpenJournal()` 生成本次手记；归零时 `tab = page = 0`。复用现有 `GearOverview / CraftGuide / Skills / ShowJournal`，不要每帧重开。原各面板鼠标返回令 `tab == 0` 后，同次 GUI 回调调用 `game.CloseSite(); controls.Flush();`，否则下一帧会重开。键盘返回和暂停均用当前 `Pause` 映射。若保留直达面板按钮，须走同一入口或单独拦截输入，不能让未登记的 `tab` 后台步行。

4. 八张图按 [layers-v02](../../../art/maps/dusk-town-rework-v1/production-a/layers-v02/progress.md) 顺序显示。`game.TownVisualState` 每次读当前 `WorldService`，勿长存 `GameProfile` 或自行翻灯。`town_base` 常开；`town_bridge_open` ← `BridgeOpen`；`town_clock_stopped / town_clock_ringing` ← `!ClockRinging / ClockRinging`；`town_lamp_gate_on` ← `GateLit`；`town_lamps_all_on` ← `AllLit`；`town_inn_open` ← `InnOpen`；`town_lamplighter_rescued` ← `LamplighterRescued`。全街亮时门灯也开；修钟仍用断桥掩模。`ClueHidden` 仅随已发现的点灯人事件隐藏裂墙，不是预览键。

| 站点 ID | 动作 |
|---|---|
| `gate` | 原 `Options` 完整路线、交付、分支、练习、回访、分页。 |
| `notice_board` | tab 4；首章公告或地区 `Deliver` 存在时并列手记和实际交付。打开手记不领奖。 |
| `storage` / `workshop` | tab 1 / 2。 |
| `dojo` | tab 3；仅在原 `OfferPractice` 提供两项时并列技能与练习。 |
| `inn` | 默认返回，确认休整调用现有 `WorldService.RestAtInn`。从服务提交结果取营业状态。 |
| `bridge` / `clock` | 只选中当次 `OfferFirstChapter` 提供的对应修复，原 `ReviewFirstRepair` 二次确认，默认取消；无资格时仅显示提示。 |
| `cracked_wall` | 线索；只有 `CanRevisitTower` 与实际回访选项同时存在才可再进旧塔，由真实战斗触发救援。 |

## 已验证与限制

`python -B .agents/plans/m4/play-town-actions/verify.py`，完整通过副本 [run-82d4f8cb9bd140c698665d30638c492a](../../../tmp/m4-play-town-actions/run-82d4f8cb9bd140c698665d30638c492a/)。拒绝正式路径、旧包路径、错误层级、硬链和重复安装；Unity 所附 Roslyn C# 9 离线编译完整运行程序集。PowerShell 独立进程替换硬件键盘，实际调用 `InputRouter`、`TownInput`、`CampaignControls`、战斗模拟和档案服务。每次新建私有 v3 档与键位档。

- 桥、钟两档：改绑 Q/K/E/F7 并重读，旧交互和旧移动键无效；暂停、设置拦截、菜单与走路互斥。四面板请求、裂墙线索及旅店取消不写档；锁 `.tmp` 使休整失败后重试，重读营业。
- 两档实际 C1-01 首胜拿绳后仍不能修，交巡山记录才开放；山门和地标两种入口、默认取消、方向和确认同帧、返回、锁写失败重读、重试、扣绳一次及双向封锁通过。勘察、简报后 1180 XP，C1-04 普通首胜 1460 XP，重读只有门灯。
- 两路普通回访均不重复发奖、主线不变；钟路改绑交互实际打断一次。再次回访由守门人实战撞墙，锁写时 Pending 不放行，全街仍暗；重试后只发一次 80 XP，重读后门灯、全街、归灯、线索隐藏一致，不能再回访。
- 桥路继续实战：C2-01 地区交付写失败时，暂停、快存、站点与菜单操作均未越过 Pending；解锁重试、重读后继续至 C3-04 道场，验证技能面板请求、两项练习进出，退出练习档案无变化。

未执行地图脚点与画面联调、鼠标/真人键盘、真实 Unity 面板、音效、完整 90 级或七组合包回归。导航、人物、图层绘制、UI 接线、最终存档重开与实际构建由唯一汇合者验证。token 用量或压缩阈值不可读取，无法精确判断 90%；项目级交接由主会话统一保存。
