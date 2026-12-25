# M4 P0 设置菜单 · 首步规划已交

2026-12-25 上海 20:09，`D:/dnf`，`master` @ `ffbfc53`。交付[共用接口草案与 8 组待验用例](contract.md)，仅本目录两份说明。按[调度 20:06](../../dispatch.md)与[版本计划 §6.5、§9.2](../../../../docs/版本详细计划书-v1.md)完成静态规划。未实现、未启动 Unity 或 Player、未生成音频、未读写玩家档、未改正式工程或上游、未提交。

- 基线：[六包版](../play-build-next/progress.md) `inputs.json` 实测 SHA-256 `a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd`。对照 [play-town-actions](../play-town-actions/progress.md) 的候选适配器，不假设七包汇合已接入。核对 `M4Game`、`CampaignHud`、`CampaignControls`、`CombatAudio`、输入路由与改键页、显示构建默认值。已检查草案 11 个相对链接可达、示例 JSON 可解析、列出 S1–S8；不代表运行验收。
- 已向 `play-sfx`、`play-bgm` 同步 `AudioPrefs → AudioMix → ApplyMix`。沿用 `system.mute`（默认 M）仅切音效；菜单外即时保存，声音页仅预览，改键仍独立即时保存。显示试用超时、失焦或取消时回退。偏好独立 `CampaignProfile/preferences.json`，不写角色档。音效和音乐各自消费增益；设备恢复、切场、预警让位不修改偏好。
- 后续组在新副本统一接线前须再核对最新暂停导航、`TownInput.Frame` 与 HUD 的焦点归属，替换两处旧开关，补改键页键盘选行和离层释放屏障。待实装后用隔离档跑 S1–S8，分别交角色零写入证据、显示回退、设备切换、静音通关和真人试听记录。此计划不触发构建或接入。

token 用量或压缩阈值不可读取，无法精确判断 90%；项目级交接由主会话统一保存。
