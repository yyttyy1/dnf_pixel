# M4 · 音乐、音效与设置 Win64 候选

2026-12-25 23:15 上海，`D:/dnf`。**[独立入口 Campaign.exe](../../../tmp/m4-sound-win64/Player/Campaign.exe)** · [完整 Player](../../../tmp/m4-sound-win64/Player/) · [玩法说明](玩法说明.txt) · [Player.sha256](Player.sha256)。非开发 Win64，128 文件，135,394,480 字节。请复制整个 Player 到可写目录再启动，首次运行在程序旁建立 `CampaignProfile/`。此处交给协调组只读打包；未打 ZIP、改展示页、发布或提交。

镇内右上角或 Esc 暂停页进入「游戏设置」；上下选项，左右切页/调整，Z 确认，Esc 取消。声音可试听，M 只切换音效。显示试用 15 秒，保留后仍须保存；改键独立即时保存。

## 来源与成品核验

- [冻结版回放与接线](../sound-integration/progress.md)仅回读，未重复运行。`run-hdz4rz50/Project` 的 419 项逐一核对，复制到全新 `.agents/tmp/m4-sound-win64/Project`；仅调整 `Assets/Editor/BuildCampaign.cs` 的私有目录、产品名及音频导入守卫。75 个运行脚本与上游一致。[构建输入](../../../tmp/m4-sound-win64/inputs.json) SHA-256 `3338dba68f32945facfbc02ca76c8fe5a6d13fac625be28381fa1aeccaa6bda4`。
- [build.py](build.py) `stage`、`build` 仅适用于未使用目录，现有包防覆盖。检查 Unity 等构建进程空闲、11 项包均为内置版本、Unity Connect 关闭，沿用 [20:15:34 版](../play-world-join/progress.md) 的 `-batchmode -nographics -noUpm`、子进程本地拒绝代理和私有输出守卫。Unity 2022.3.62f3 `BuildOptions.None`，独立产品 `DuskTownAudioHdz4rz50`。[build.log](../../../tmp/m4-sound-win64/build.log) 有本地授权握手/更新失败提示及 844–845 行两条 `SUCCEEDED(hr)` 断言，3476 行构建完成、3485 行正常退出，退出码 0。
- [audit.py](audit.py)、[inspect.ps1](inspect.ps1) 在运行前核对成品。按冻结 WAV 与 Unity 导入信息核对 48 kHz、16 位、声道和样本数；再逐段读取成品 `resources.resource`，3 首双声道镇/普通战/首领试炼循环（96/80/72 秒）和 44 段单声道短音的 PCM **逐字节一致**，[偏移与哈希](../../../tmp/m4-sound-win64/audio.json)。30 项地图数据原样保留。
- [实产 DLL 检查](../../../tmp/m4-sound-win64/inspect.log)：使用 Cecil 和只读 [Inspect.cs](../gm-release-check/Inspect.cs) 检查 GM 类型、入口、内存角色、相关调用均不存在；无开发调试、玩家连接、自测脚本或试听混播。`M4Game.DataFolder` 取程序旁 `CampaignProfile/`，Awake 与 InitPreferences 显式给出 `save.json`、`input.json`、`preferences.json`，不走通用库的个人目录默认分支。成品业务 DLL 未检出网络或 PlayerPrefs 调用；镇内与暂停菜单均接 `OpenPreferences`。

| 文件 | SHA-256 |
| --- | --- |
| Player.sha256 | `29ee3d571ca32e307a6cde56203e18e66a98806d92bc16733247fb6e17b56d5f` |
| Campaign.exe | `f5f73d8616a2500e0fb0223d83774e2d7f6a74c1bbdad772f4fefc9bf5812036` |
| Campaign_Data/Managed/Assembly-CSharp.dll | `bf80609a697eec2cc2483a3713cd0f432c5a18ea4985edd4a4e6decd35957905` |
| Campaign_Data/resources.resource | `3bd53f0d7e1a1eec7b29f1632ef3c2050045ae3610740af4dad58f7dc4957ad6` |

## 启动与重开

[smoke.py](smoke.py) 只运行清单一致的全新隐藏副本 [startup-1798211631075488000](../../../tmp/m4-sound-win64/startup-1798211631075488000/)。[首启](../../../tmp/m4-sound-win64/startup-1798211631075488000/first.log)、[静音重启](../../../tmp/m4-sound-win64/startup-1798211631075488000/muted.log)、[损坏配置重启](../../../tmp/m4-sound-win64/startup-1798211631075488000/malformed.log) 三次均进入 D3D11、八层两掩模、H11、南门、C1-01 Lv.1，退出码 0，无异常。三次镇内进程快照 TCP、UDP 均为 0；仅为快照。首次和第三次带 `-noaudio`，静音重启未带该参数。三次 FMOD 均报告无可用设备，转入无声软件输出。

首次生成 v3 角色和按键。用 [preferences.ps1](preferences.ps1) 在专用目录调用成品 DLL 的设置读写，保存窗口 960×540、音乐 43、总静音；重开文件未变，重读两路增益均为 0。截断测试设置再重开，保留原件，成品读取回退到安全默认 80/60/80，增益 0.48/0.64；角色与按键字节均未改。三次后交付目录仍无档案。末条中文结果已落盘后，控制台解码曾失败；脚本已显式设 UTF-8，[collect.py](collect.py) 读取原日志并收齐[核验结果](../../../tmp/m4-sound-win64/startup-1798211631075488000/results.json)，未重复开游戏。需回读可从根目录执行 `python -B -X utf8 .agents/plans/m4/sound-win64/collect.py`。

设置数值通过成品 DLL 验证，窗口内没有模拟人手点击。待真人键鼠、显示预览及回退观感、长循环/切场/警示与密集命中叠播听感、设备热插拔和静音完整通关；不作 M4-D 或真人验收。未改正式工程、旧包、上游源码、数值、时钟、玩家档、系统配置或全局记录。token 用量或压缩阈值不可读取，无法精确判断 90%；本文件在独占目录内交接。
