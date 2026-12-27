# P18 · 双钟远征 · 本机 HUD

2026-12-26，D:/dnf，master。已交 J27/J30 的独立实现、映射和离线验证。接口已与 P13、P14、P19 对齐。未改共享工程、正式档、双钟练习、战斗裁决或结算。

同一返照第 35 拍：[房主 · 东钟](Preview/exchange-host.png) / [客机 · 西钟](Preview/exchange.png)。[双站 50%](Preview/hold.png) · [护阵与脉冲](Preview/ward.png) · [救援 60/120](Preview/rescue.png) · [失败重试](Preview/failure.png) · [贡献](Preview/contributions.png) · [失联](Preview/reconnect.png) · [松键](Preview/release.png) · [单人第二钟](Preview/solo.png) · [640×360 最前沿](Preview/front.png) · [480×854 竖屏](Preview/portrait.png)。均为 C# 真实绘图指令离线采样，使用 J23 原创图集与本机微软雅黑；不是 Unity 截屏。

## 接入与回退

1. J26 锁版后先核 J22 LanPeer、J25 Trial 与 P13 TrialHooks 增量是否已吸收；按 J27、J28 引入 P13 和 P14。此次验证从 J23 `0be22486…77d22` 副本起，只取 J22 的 `LanPeer.cs` 差分、J25 的 `Trial/trial.patch`、P13 的 `TrialHooks.patch` 后编译。未锁版的 P13/P14 与 J25 只证明本次接口。逐文件 SHA-256 在 [inputs.sha256](inputs.sha256)，相对 `.agents/`，本次清单 SHA-256 `ee5f6054229f67ecbe9b7768101a53c975bc76a166c44ede7a301bb9116d4b19`。
2. 同一 Campaign 程序集接 `Runtime/*.cs`、`Adapters/RaidHudAdapter.cs`；不要导入 `Checks`。沿用 `P4/duel/{actors,eraser}`、`P4/mageart/hero`、`P4/finale/{twilight,dawn,shade,ring}`。采用 TrialCueHud 的脚点投影、末拍倒计时、实时键位原则，沿用 CoopDuel 的房主帧、raidart 8×6 图集、双钟占位和救援表现，独立于练习房。P19 纯 C# 接口如下：

```csharp
var canvas = new RaidHudCanvas(); // 复用，Render 开始清空
var view = RaidHudAdapter.Project(snapshot, seat, new RaidHudKeys(), link);
RaidHud.Render(view, 1280, 720, canvas);
```

3. 正式远征根 `OnGUI`，未缩放、未进 GUI 分组，拿到当前 `RaidFrame` 后只绘一次。房主取 `EraserRaid.Snapshot()`；客机取 P19 解出的房主快照，禁止本地补拍。单人 `seat=0, link=null`；联机 `0=房主, 1=客机`。配置页/大厅等由外层画，失焦清键、重试、退出、结算控件和切页也由外层处理；此处仅显示按键意图及状态，网络超时不补造胜利。该视图包含战场背景及角色示意，替代这一页的全屏显示，勿与 TrialFightHud/CoopDuel 重叠。

```csharp
// 成员：readonly RaidHudUnity raidView = new RaidHudUnity();
var labels = RaidHudUnity.ReadKeys(keys); // 当前 InputRouter，可在 Changed 时更新缓存
raidView.Draw(RaidHudAdapter.Project(snapshot, seat, labels, link), font);
```

4. 只投影快照，不另建判定、计时、随机或发奖。客机失联遮掉旧操作，房主短断仍有读招；双方各看自己的松键状态。站钟一划为本机、两划为同伴，白线为到位、绿色为本人留印；占钟、救援和留痕延时均取房主字段。显示生命、蓝量、共鸣、契约与打断冷却；P13 没有完整动作帧、装备外观与其它技能冷却，用项目图集表示职业、朝向和腾空状态，不推测命中动作。需要回退时断开正式远征绘制调用，撤掉上述两个目录的新增文件，恢复 J26 原入口，无档案迁移。

## 实证及限制

在 D:/dnf 执行 `python -B .agents/plans/p4/prep/P18/Checks/run.py`。脚本仅读受检来源，复制到 `.agents/tmp/p4-prep-p18/run-*/`，编译 C#9 Campaign（含 IMGUI）及 .NET 8 回放；验证用 P13 的 RaidPilot、P14 的 ExpeditionLoop，合成键位档和构筑，只连 127.0.0.1。需要本机已有 .NET 8、Roslyn 引用、Git、Python/Pillow 与中文字体。本次 `run-e7l3zp38`；[输出](results.txt) · [绘制检查](geometry.csv)。

- C#9 编译通过，仅 J23 `M4Game` 既有三项 CS0169。剑士、召唤师单人，双剑、剑召、召剑、双召均经实际 Step 到六段终局。2,441 次无音频渲染，80,164 个文本框；真实按键重绑、末拍 0.01 秒、超时重试、倒地双方视角、救援恢复均通过。
- P14 本机真实 TCP 回环传递 P13 JSON 样本，验证失联、房主保留读招、重连按住旧键、松开、断线超时。离线绘制 26 帧，含 640×360、640×480、480×854、1194×672、1440×600，命令未出界、所查字框无重叠。最前沿 Y=582 的实战脉冲下缘与快捷栏在 640×360 留 2 像素。竖屏利用上下留白，抽样最小 11 px。可在新运行目录检查全部 `hud-*.json`、`hud-*.png`。
- 尚待 J26 锁版核差、J30 实际流程、Unity 字体与 IMGUI 实机、两台设备及真人手感；脚本未启动编辑器或 Player。本次静音验证为无音频依赖的读招与绘制回放。未验证实体设备的静音切换，未覆盖全部字体和房间。P13 新增折线/返照救援宽限已按 `ExtraTicks` 显示，本次实际救援取倒流阶段。

token 用量或压缩阈值不可读取，无法精确判断 90%。本分工只写 P18 包和专用临时区，集中交接由龙维护。
