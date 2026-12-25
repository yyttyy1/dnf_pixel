# M4 旧塔回访与冒险手记 · Win64 隔离试玩

2026-12-25 上海 19:42:55 构建，19:43 独立副本启动通过。`D:/dnf`，`master` @ `ffbfc53`。入口 [Campaign.exe](../../../tmp/m4-play-build-next/Player/Campaign.exe)，请保留整个 `Player/`，放在可写目录。随包附 [玩法说明](玩法说明.txt)。存档与键位在程序旁的 `CampaignProfile/`，交付时不含此目录。仅写本目录和 `.agents/tmp/m4-play-build-next/`，未改旧包、上游、正式工程、数值、时钟或玩家档，未打 ZIP、改页面或提交。

## 输入与产物

- [run.py](run.py) 按 17:36 的 `m4-join-review/inputs.json` SHA-256 `3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991` 核过全部 207 项。该版 Editor 已重写的 `ProjectSettings/ProjectSettings.asset` 仅读取正式工程的同哈希字节。没有复制 Library 或档案。在新 `templates/` 按 `play-routes → play-practice → play-rescue → play-journal → play-gear → play-craft` 各调用一次 `apply.py` 的 `install`。前两步三份运行脚本均匹配 19:23 清单 `0cb1f62392ce13596d469dc2555c4d5b471512e7b7863f3c154ce793e7c483cf`。各步锚点、变更范围和最终 HUD 分流通过，无合并冲突。只有 `BuildCampaign.cs`、`Campaign.cs`、`CampaignControls.cs`、`CampaignHud.cs` 变化。
- [输入及每步哈希](../../../tmp/m4-play-build-next/inputs.json) SHA-256 `a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd`。Unity Roslyn 离线编译后锁定清单，复核每项字节和项目 Assets 白名单、11 个内置依赖。`M4_PRIVATE_OUTPUT`、私有路径和已有 Player 防护保留，Python 已实测拒绝覆盖，产品名 `DuskTownPlayBuildNext`。
- Unity 2022.3.62f3，`-batchmode -nographics -noUpm`。`build.log` 初次授权握手报错，随后本机授权解析成功；644–645 行有两条 `SUCCEEDED(hr)` 断言。2711 行报告 `M4 player ready`，2903 行批处理成功退出。`smoke.py` 只复制五个运行组件到 `startup-1798199001733098500/`，隐藏窗口原样启动；`player.log` 第 27 行进入 C1-01 山道入口 Lv.1，D3D11、新建 v3 存档和按键档、退出码 0 均通过。无音频设备，回退静音。
- [Player.sha256](Player.sha256) 以 Player 为根，126 文件共 78,465,092 字节，清单自身 SHA-256 `e5c15533ec4028bf78cd7c125cf95711dcd559d1307b5dfe829d446e9d10b392`。程序 SHA-256 `f5f73d8616a2500e0fb0223d83774e2d7f6a74c1bbdad772f4fefc9bf5812036`，`Campaign_Data/Managed/Assembly-CSharp.dll` 为 `4d4504b8967567f60f2f4928c4d532019f8652a3663a3e5b818e8d42ef1d92b6`。文件列表无测试源码、日志、存档；程序集中未见探针、BattlePilot 或 TrialInputs 类型名。

## 合包回归

以下均在新版运行脚本上离线执行，硬件输入、绘制和点击用替身。九组进程各自的独立测试目录见 `.agents/tmp/m4-play-build-next/<组名>.log` 首行。

| 组名 | 实测结果 |
| --- | --- |
| campaign | 追斩 AAA 到 Lv90，16 房、36 个结算检查点，改键、重试、试炼超时再战、额外槽禁用、胜利后保存并重读。 |
| routes | 标准、桥、钟、混合均 Lv10 / 1880 XP 进 C2-01；互斥、勘察 690/420 XP、补打防重、写失败回滚、默认和改键敲钟通过。 |
| parry | 9 例。默认第 119 tick 精挡、157 起手、169 命中；试炼含 R 重试均禁 F/Q/H，D 可用。 |
| practice | 11 战后交付失败锁定，交付成功 Lv58 开练。早扫和迟反、双中 32 MP、精挡反击 12 MP、改键、暂停、重练、主备档与键位字节及时间不变、C3-04 恢复正常出战均通过。 |
| rescue | 三路回访战败重试、普通重复胜利不发奖、锁写失败重试仅一次、实际撞墙救援 +80 XP；首战已救不再显示。满级补救 +0 XP，权益落档。 |
| journal | 63 次翻阅，含 Q 改绑、三章迟做支线、修复取消与勘察补打。`ending.ps1` 另用本轮 campaign 结局测试档验证「旅程已完成 / 已通关 · 可再战」，主档内容及时间不变。 |
| gear | 新档及构造测试库存：四组 12 槽、20 定义及同名实例，门槛、净增益上限、预设隔离、穿脱切换锁写回滚与重载。 |
| craft | 构造测试库存：14 制作、2 升阶，首通和随机来源、预留、取消、满包同名跨页 #8 共用预设、制作和升阶写失败重试、只升目标件至 2 阶。 |
| tabs | [Tabs.part](Tabs.part) 使用同一 HUD 的实际 `Update`、`TownHud` 和全部四个菜单分支。Lv58 练习和 Lv90 试炼分别保留六项，第一屏五项、第二屏旧塔；手记同屏列全六项并标记选中行。实测翻页、查看旧塔线索、切章节、装备、工坊跨页与升阶重开、技能、Q/P 重读和旧键隔离。补救后五项、无翻页、手记已救出。浏览全程档案不变。 |

从 `D:/dnf` 复验：`python -B -X utf8 .agents/plans/m4/play-build-next/tests.py`，可追加组名。`pwsh -NoProfile -File .agents/plans/m4/play-build-next/ending.ps1` 读取通过的 campaign 测试档；`python -B -X utf8 .agents/plans/m4/play-build-next/smoke.py` 另开启动副本。已有交付包，勿在此目录重建。

仅启动检查使用实际 Windows 程序。未做真人全程、鼠键手感、界面与字体渲染、灯层画面或听感验收。镇内仍为出发菜单，沿用临时表现。token 用量或压缩阈值不可读取，无法精确判断 90%；项目级交接由主会话统一维护。
