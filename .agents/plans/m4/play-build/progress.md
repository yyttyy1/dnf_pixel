# M4 三线与舟册练习 · Windows 隔离试玩

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。19:23:44 构建，19:25 隔离启动通过。入口 `D:/dnf/.agents/tmp/m4-play-build/Player/Campaign.exe`，请保留整个 `Player/`。[玩法说明](玩法说明.txt) 同步随包附上。程序旁的 `CampaignProfile/` 自动存档；交付目录没有测试档。

本轮只写 `.agents/plans/m4/play-build/` 与 `.agents/tmp/m4-play-build/`。未改正式项目、上游包、此前的 Player、用户档、平衡、素材或终局授权；未提交、推送或发布。原有地图与临时表现沿用，出发厅为菜单。

## 构建和证据

- `run.py` 按 17:36 `.agents/tmp/m4-join-review/inputs.json` 的固定 SHA-256 `3B3620B46FA22FB39E5CEAB3E0EDC6B94756420C1C9DC852F2F9B69955EF2991` 校验 207 项输入。原编辑器重写的 `ProjectSettings/ProjectSettings.asset` 从项目只读取同哈希字节。将 `unity-join/*.cs.in` 独立复制到新 `templates/`，替换私有构建入口，依次调用 `play-routes`、`play-practice` 的 `install(path)`。最终仅 `BuildCampaign.cs`、`Campaign.cs`、`CampaignControls.cs`、`CampaignHud.cs` 改变。`play-parry` 仅提供回归，无运行时改动。
- Unity 2022.3.62f3 Roslyn 离线通过；本机 11 项内置依赖匹配，`-batchmode -nographics -noUpm` 构建 Windows x64 成功。`build.log` 离线刷新许可失败，随后本机授权解析成功；初始化扩展有两行 `SUCCEEDED(hr)` 断言。日志第 2711 行 `M4 player ready`，第 2720 行批处理正常退出。Python 和 Editor 两处拒绝覆盖已有 `Player/`，已实测 Python 拦截。
- 新 `inputs.json` SHA-256 `0CB1F62392CE13596D469DC2555C4D5B471512E7B7863F3C154CE793E7C483CF`；`Player/Campaign_Data/Managed/Assembly-CSharp.dll` SHA-256 `94E7F3EC5CDB7B1B183768C18DE4420E8987022357B4CD0AF2BC02ACD3FC4405`。
- `smoke.py` 仅从新包复制运行文件到 `startup-1798197893349771500/`，隐藏父窗口，启动原样程序，核对进程后关闭本次子窗口。`player.log` 第 24 行进入 C1-01 山道入口 Lv.1，D3D11、新建 v3 存档和键位档、退出码 0 均通过。音频无设备回退静音，未验听感。

## 控制器回归

`verify.ps1` 使用同一合包源码，在各自的 PowerShell 进程替代硬件键盘，仪器和测试档都不进入播放器。以下目录均在 `.agents/tmp/m4-play-build/`。C1-01 启动以外均为离线逻辑验证，未做真人键鼠、完整 Unity 实机流程或画面验收。

| 套件 | 结果 | 独立档目录 |
|---|---|---|
| campaign | 标准线追斩 AAA，16 房、36 结算逐次重读，Lv10/35/65/90、暂停重试、改键、施放，试炼禁用额外技能、超时重试、结局保存通过 | `probe-campaign-80fcc9e9fabe461687caf4e420ad00a6` |
| routes | 标准、桥、钟、混合四档均到 Lv10 / 1880 XP 并进入第二章；互斥、写失败重试、690/420 XP 勘察、补打防重、默认与改键敲钟每场一次通过。未测点灯人救援 | `probe-routes-5d004d5c9d2e44ca880780eb081ff267` |
| parry | 九例通过，C3-02 第 119 tick 精挡，157 起手，169 命中，目标 660→527.2；试炼及重试仍禁额外槽，D 可用 | `probe-parry-38e60b947b584cf0a0ea45315882fc8a` |
| practice | 11 战、舟册交付失败锁定、成功 Lv58 开练；双中 32 MP / 精挡反击 12 MP，改键、早扫和迟反、取消、暂停、重练均通过。存档、备份和键位字节及修改时间不变。正常首通 C3-04 只计一次并关闭练习 | `probe-practice-f1799670b7bf42ddb8e1f3e1efdb240b` |

从工程根目录复验现有工程可运行 `pwsh -NoProfile -File .agents/plans/m4/play-build/verify.ps1 -Suite campaign`，将 `campaign` 依次替换为 `routes`、`practice`、`parry`。启动检查为 `python -B .agents/plans/m4/play-build/smoke.py`。仅在**空的独立工作目录**，先执行 `run.py` 准备及编译，验证后才用 `run.py --build`。本版已有包，两个命令都将拒绝覆盖。

## 后续独立版接入建议（未执行）

1. 独占新的 `.agents/plans/m4/play-build-next/` 与 `.agents/tmp/m4-play-build-next/`。只复制本目录脚本/模板、说明；新副本须先统一更新 `run.py` 的 `WORK`、`BuildCampaign.cs.in` 的工作目录校验与产品名、`verify.ps1` 目标和说明。`smoke.py` 从同级 `run.py` 导入路径。保留 `M4_PRIVATE_OUTPUT` 双重核对、路径及已有 `Player/` 拒绝保护。旧版工程、所有 Player、账号和本版 `templates/` 均只读，不复制 `Library` 或玩家档。
2. 用原 17:36 快照重建首章→练习模板，在下一版独立目录内核对本版三份运行时代码哈希与 `inputs.json` 相符，再依序 `play-rescue → play-journal → play-gear → play-craft` 逐个调用 `runpy.run_path(str(M4 / group / 'apply.py'))['install'](templates)`。如选择 `.cs`，则在独立 `Project/Assets/Scripts/Adventure/` 上执行相同顺序，之后重新采集清单和编译；两种入口只选一种。若补丁新增 `.cs.in`，须扩大文件映射并复核无测试脚本混入。每步确认锚点、输出差异和 HUD 页签互斥，冲突即停止并在新副本修复。
3. 新工程独立编译、复跑以上四组与四个新增功能的回归，含救援未完成/已完成、路线+练习同屏菜单、日志/装备/工坊切页与改键、写失败回滚、终局槽仍关闭。脚本与清单锁定后由单一构建会话运行**新版** `run.py --build`，再做新版 `smoke.py` 与哈希留档。以上四项均未进入本包。

token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主会话统一维护。
