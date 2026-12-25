# M4 音频与设置唯一汇合候选

本包以 `M4-play-20261225-201534-win64.zip` 的私有解压副本为基线，把上一包的设置、SFX 事件路由和 BGM 状态机验证夹具汇合到一个独立候选中。它只验证可接规则和边界，不修改 Unity 场景、正式工程或冻结包。

目录：

- `apply.py`：把候选复制到 `.agents/tmp/m4-play-audio-join/` 下的另一个私有目录，可选复制只读 Player 基线；有路径守卫。
- `../../tmp/m4-play-audio-join/Candidate/`：.NET 8 离线汇合夹具。
- `../../tmp/m4-play-audio-join/Player/`：从 20:15:34 ZIP 解压的私有 Player 副本。
- `../../tmp/m4-play-audio-join/verification.json`：机器验证结果。

运行：

```powershell
pwsh -File .agents/tmp/m4-play-audio-join/run-join.ps1
python .agents/plans/m4/play-audio-join/apply.py --with-player
```

验证覆盖 S1–S8、T01–T10：设置预览/取消/保存/损坏回退/恢复默认/角色档隔离/非法提交回滚，音效预警去重、格挡与破招、城镇/工坊、试炼、失败音、静音，BGM 场景切换、循环游标、预警让位、暂停、失焦和无设备。

最终原创音乐、真实声卡听感、Unity 场景接线和 `CombatAudio` 八个原音色仍需后续唯一接入组或真人验收，不能由本包宣称完成。
