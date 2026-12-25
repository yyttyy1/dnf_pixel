# M4 隔离手操入口 · Windows 试玩版已构建

## 2026-12-25 17:36 上海 · 当前版本

- 可玩入口：`D:/dnf/.agents/tmp/m4-join-review/Player/Campaign.exe`。保留整个 `Player/` 目录，见 [玩法说明](玩法说明.txt)。启动后在程序旁的 `CampaignProfile/` 保存独立 `save.json`、备份与 `input.json`，正式玩家档与下文旧包未使用。发布包不带测试档。仅本地试玩，未提交、未发布。
- 镇内新增「技能 · 装配」：从成长表读取 20/40/60/80 级四招，用当前按键显示 F/G/H 三格。支持替换、卸下、拒绝重复、拒绝未学/战斗/待结算状态更换；成功后由原服务原子保存。章节 HUD 显示技能名、改键、冷却、蓝量不足、待完美格挡。终局保留原基础技能与跳跃，不启用额外技能槽。
- Windows x64：`run.py` 和 `BuildCampaign.cs.in` 现在仅定向 `m4-join-review`。Unity 2022.3.62f3 Roslyn 与真实 Windows 构建均通过，`build.log` 有 `M4 player ready`。`inputs.json` SHA-256 `3B3620B46FA22FB39E5CEAB3E0EDC6B94756420C1C9DC852F2F9B69955EF2991`，`Player/Campaign_Data/Managed/Assembly-CSharp.dll` SHA-256 `6239AED01C020062AFA42F51E2731B41B4F04B4F6313E04CAEF3B5579C4A7465`。
- `verify.ps1` 和 `Probe.cs` 在测试进程替代硬件键盘，复用生成工程的真实 `CampaignControls`、`InputRouter`、`Campaign`、战斗和存档服务；仅测试时引用 `BattlePilot` 与试炼输入脚本，均未打进播放器。用追斩构筑、标准线、AAA 分支从新档完成 16 房、36 次首通/交付/选路，每次重新创建会话重读 v3，Lv10／35／65／90 章末核对通过。C1-01、C2-03 暂停/死亡/R 后 HP、MP 满且档案字节未变。F 改 Q 后重开生效、旧 F 不触发、零步短按保留，Q/G/H 分别实际启动旋风/刃风/天落，招架装配与替换成功，未验证招架反击命中。试炼额外槽封闭、超时 R 重试、胜利后 Z 提交结局并重读通过。测试档只在 `m4-join-review/probe-d1515141a340463b8eff3b70f4a70fb6/`。
- `smoke.py` 将新播放器复制到独立目录，以离屏窗口启动原样程序，验证 D3D11、C1-01 山道入口、新建 Lv1 v3 和键位档并正常关闭。日志 `m4-join-review/startup-1798191321468031200/player.log`。无真人操作、界面截图、音效或全程 Unity 实机验收；16 房为控制逻辑测试。首章走标准线，无修桥/敲钟入口。角色、地图、特效为旧版临时表现，未接入 B1 或新城镇资源。

从 `D:/dnf` 运行，已有可玩包时先保护其目录和个人档；`--build` 会重建当前副本，不触碰下方首版。验证脚本每次新建独立临时目录。

```powershell
python -B .agents/plans/m4/unity-join/run.py --build
pwsh -NoProfile -File .agents/plans/m4/unity-join/verify.ps1
python -B .agents/plans/m4/unity-join/smoke.py
```

token 用量或压缩阈值不可读取，无法精确判断 90%；本包记录由主会话汇总。以下仅为历史快照。

## 旧版进度

- 独占目录 `.agents/plans/m4/unity-join/`，工程、构建、账号与测试均在 `.agents/tmp/m4-unity-join/`。主项目、上游包及玩家档只读。
- 首版已通过 Unity 2022.3.62f3 的 Roslyn 和 Windows x64 构建，D3D11 私有播放器进入 C1-01 出发厅。此时尚未加入后续技能槽调整。当前正核对章节 F/G/H 装配、输入路由、失败重试、交付与读档。终局仍使用原有技能。
- 不能推断真人试玩、成品地图、美术或完整 M4 验收。token 用量或压缩阈值不可读取，无法精确判断 90%。

## 2026-12-25 · 暂停归档

- 已有可用首版：`D:/dnf/.agents/tmp/m4-unity-join/Player/Campaign.exe`（14:42 构建）。同级 `Player/CampaignProfile/` 是独立档。`interactive.log` 于 14:49 记录 D3D11 进入 C1-01 山道入口 Lv.1，音频设备回退静音。该证据只覆盖首版启动。
- `CampaignControls.cs.in`、`M4Game.cs.in`、`run.py` 和私有 `Campaign.dll` 为 16:46 的后续版本；有 F/G/H 输入路由，尚缺镇内装配界面、战斗槽位提示、改键与实际施放、失败重试、交付和读档复验，未生成对应新版播放器。终局仍沿用基础技能。
- 恢复入口：先看本目录 `run.py`、`CampaignHud.cs.in`、`CampaignControls.cs.in` 与 `Campaign.cs.in`。保护原有 Player 和独立档，另建隔离副本并核对 `BuildCampaign.cs.in` 路径保护再构建；勿直接在原路径用 `--build` 覆盖旧版。本轮按用户要求仅归档，未改代码、未构建、未运行玩家程序。
