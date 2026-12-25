# M4 音频与设置隔离候选

本包以 `M4-play-20261225-201534-win64.zip` 解压出的 `tmp/m4-m4-audio-impl/Player/` 为只读基线，未修改原包。候选实现位于 `tmp/m4-m4-audio-impl/Candidate/`，是可独立运行的 .NET 8 验证夹具，供后续 Unity 汇合组接线时复用规则；它不声称已经接入正式工程，也没有制作最终原创音乐。

候选覆盖：

- `AudioPrefs` / `AudioMix` 的总音量、音乐/音效分轨静音和一次增益计算。
- 独立 `CampaignProfile/preferences.json` 的读取、版本校验、损坏文件保留、临时文件写入、回读校验、`.bak` 和原子替换。
- 设置草稿的预览、取消、恢复本页默认和保存；草稿过程不写 `save.json`。
- 音效事件的 A/B/C/D 优先级、按局号/步号/来源/类型去重、预警让位标记、静音/失焦/无设备丢弃。
- 镇 / 普通战斗 / 首领三类 BGM 状态、循环游标、暂停衰减、预警让位、失焦和无设备静音。

运行：

```powershell
pwsh -File .agents/tmp/m4-m4-audio-impl/run-candidate.ps1
```

实现只在本目录生成编译输出；运行夹具使用系统临时目录并在退出时清理。最终音频资产、Unity 场景和正式工程仍等待唯一汇合组。
