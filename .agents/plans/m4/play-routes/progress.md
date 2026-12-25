# M4 首章三线试玩增量 · 2026-12-25 上海

`D:/dnf`，`master` @ `ffbfc53`。首章三线与敲钟控制已交合包组。只写本目录与 `.agents/tmp/m4-play-routes/`，未改上游、正式工程、平衡、终局或玩家档；未提交、未启动 Unity Editor。

## 应用

- 将 `unity-join` 17:36 的 `*.cs.in` 复制到新的 `.agents/tmp/m4-<本次合包>/templates/`。在副本调用 `runpy.run_path(str(M4 / 'play-routes/apply.py'))['install'](templates)`，或运行 `python -B .agents/plans/m4/play-routes/apply.py <副本目录>`。也可对已生成的独立 `Assets/Scripts/Adventure` 使用相同接口，二选一，不重复安装。仅补模板；构建路径、存档与说明由末端组指定。建议先叠本补丁再叠练习。
- [apply.py](apply.py) 在 `Campaign.cs.in` 追加 [FirstChapter.cs.inc](FirstChapter.cs.inc) 的 partial，把 `Refresh` 首章切为 `OfferFirstChapter()`，区域选项后追加 `OfferFirstBacktrack()`；`CampaignControls.Frame` 在实际固定步前处理交互键；`CampaignHud.FightHud` 显示当前键名、敲钟机会和已用状态。沿用主界面键鼠选项，取消修复为确认页默认项。`WorldService.PreviewRepair/Repair`、`AdventureSession`、`ChapterGate`、`ChapterClaims`、`FirstClear`、`ChapterRoute` 仍是判定与支付依据，不添加档案字段。
- 玩法说明可替换「首章走普通山道」：交巡山记录后可继续普通山道，或修桥、修钟楼。修复二选一，花 1 根暮铃铜丝绳；确认后勘察补经验，绕过的房间可补打领物品。钟楼路线在守门人预警或出招时按交互键（默认 Z）可敲钟一次，战败重试恢复。

## 离线验证

在根目录执行 `python -B .agents/plans/m4/play-routes/verify.py`。重用 `unity-join/run.py` 和 `journey` 全套真实候选重新装配，Unity 2022.3.62f3 Roslyn / .NET Standard 2.1 离线编译通过。工作目录 `.agents/tmp/m4-play-routes/run-487e53c2451f43a092533017ba11c03c/`，`inputs.json` SHA-256 `8df96cc5a6df859ab68bbb34ca05d268185dad098d26ed49d9277bca2837cdcd`；比对原包 `3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991`，journey 一致，仅上述 3 个脚本哈希不同。

[RouteProbe.cs](RouteProbe.cs) 用原 `Probe.cs` 键盘替身、`BattlePilot` 的输入经真实 `InputRouter`、`CampaignControls`、战斗、原子存档流程，未直接写入材料、胜利或权益。原命令已含此步，单跑用 `pwsh -NoProfile -File .agents/plans/m4/play-routes/verify.ps1 -Assets <独立工程的Assets目录>`。合包组也可编入测试进程后调 `[RouteProbe]::Run($独立空目录, "$assets/Data/CombatConfig.json")`。本次档 `probe-9c20e02daf034ac7bd2ae06e8e9eba75/`。

| 实跑 | 结果 |
| --- | --- |
| 标准线 | 4 胜，铜丝绳保留，未敲钟。 |
| 断桥、钟楼各一档 | 勘察只补 690 XP，无 02/03 实战标记和物品，2 胜结章；结章后顺序补打 02/03 至 4 胜，各发首胜包、0 XP，旧回调再战不重付。 |
| 先过 02 并交付再修钟 | 勘察只补 420 XP，结章前补打 03 只发物品。 |
| 四档共同 | 逐步重开 v3，首领首胜物品、图纸和路线记录各到位，再战无新增，交付后 Lv10、1880 XP、9 权益，实际进入 C2-01。 |

修复前缺料、取消、跨路冲突和重复请求均未多扣。锁 `.tmp` 验证修复、勘察和桥线首领支付失败无半笔写入，解锁后只提交一次。钟楼两档分别测默认 Z 和改键 Q，暂停、旧键和空闲误按不消耗，零步缓存有效；同一场第二次无效，战败 R 重试再响一次，实际收到每次挑战 1 个 `world.bell` 打断事件。

**C1-H1 边界（源码核对）**：三线 C1-04 第二阶段让 `gate_wall_charge` 撞墙，`ChapterSession` 收到 `WallStunned` 后由 `ChapterClaims` 自动单独保存点灯人救援、80 XP 与世界状态，回镇 `M4Game` 显示全街灯。上游 [settlement](../settlement/progress.md) 报告过救援实战；本轮四档均走无隐藏线。标准/桥的出发提示提及撞墙，钟线提示敲钟，均未明示救援，也无 C1-H1 独立按钮。菜单首胜后只提供交付与未打过的 02/03，未提供再进 04 补救援；回归中的旧回调仅测防重，不是玩家入口。

验证到 C2-01，仅覆盖上述离线规则与控制。未进行 Windows 构建、Unity 实机 HUD/鼠标点击、音效或真人验收。合包回归由末端组负责。token 用量或压缩阈值不可读取，无法精确判断 90%；本包记录由主会话汇总。
