# M4 声音与游戏设置 · 已冻结的离线汇合

按 2026-12-25 [20:15:34 版](../play-world-join/progress.md) 和[版本计划 §6.5](../../../../docs/版本详细计划书-v1.md) 汇合。[冻结工程](../../../tmp/m4-sound-integration/run-hdz4rz50/Project/) 是后续构建的唯一输入。此记录由 Win64 组依据留存证据补齐，未重跑或改动上游。

- [install.py](install.py) 复制 317 项基线，核对三首 48 kHz 双声道循环（镇 96 秒、普通战 80 秒、首领/试炼 72 秒）与 44 个单声道短音及音库映射，生成资源和 `SoundBank`；无试听混播。[wire.py](wire.py) 修改副本 7 个脚本，接场景、试炼、结算成功/失败、UI 与存档反馈。现有 [inputs.json](../../../tmp/m4-sound-integration/run-hdz4rz50/inputs.json) SHA-256 `96c6b6b6b2ea171b5f19d86611ab25f494d43a739d3d9e962d9286bc0f2c49d2`，补记时 419/419 项与工程逐文件一致。
- 镇内「游戏设置」与暂停页都调用 [OpenPreferences](runtime/Adventure/SettingsHud.cs)；声音、显示、按键三页共用输入拦截。`M` 仅切音效，总静音保留分轨数值。显示先试用，15 秒或失焦回退。角色 `save.json`、即时改键 `input.json` 与独立声音/显示 `preferences.json` 显式使用独立程序旁 `CampaignProfile/`，取消声音显示不撤销改键。
- [verify.py](verify.py) 使用本机 2022.3.62f3 的 Roslyn 离线编译 75 个运行脚本，[Campaign.dll](../../../tmp/m4-sound-integration/run-hdz4rz50/Campaign.dll) SHA-256 `0c966965347af32a12660b1ca7df0db00685d2a8baf817cc9e678bbdbc777d5e`。此前 [replay.ps1](replay.ps1) 的 [verification.json](../../../tmp/m4-sound-integration/run-hdz4rz50/verification.json) 留下 29 条 PASS 行，含保存、重读、坏档/新版、写锁、取消与预览回退、模拟掉设备/重连、静音、暂停、预警压低、改键冲突、镇→战、36 结算、试炼结局、桥钟、救援、练习与重试。文件 SHA-256 `fa48a48c02ea9edd2f3cf09e405aeac85b0696af40bf66603c0a91434c2e7d43`。

此阶段 `unityStarted=false`、`hardwareListened=false`。模拟播放记录不代表真实扬声器听感、实机键鼠、M4-D 或发布验收。构建、资源导入与烟测由[独立 Win64 组](../sound-win64/progress.md)另记；上游脚本保留作溯源，勿在冻结目录重复安装。token 用量或压缩阈值不可读取，无法精确判断 90%。
