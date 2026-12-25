# M4 音频与设置唯一汇合候选进度

## 2026-12-25 上海

- 状态：隔离汇合候选已完成，未接入正式工程。
- 基线：只读复制 `.agents/backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip` 到 `.agents/tmp/m4-play-audio-join/Player/`；冻结 ZIP、旧包和玩家档未改。
- 汇合实现：`.agents/tmp/m4-play-audio-join/Candidate/Program.cs` 与 `M4AudioJoin.csproj`。规则来源为 `.agents/tmp/m4-m4-audio-impl/Candidate/` 的设置、音效和 BGM 候选，汇合后补齐显示预览、损坏偏好回退、非法提交回滚、事件分流和无焦点/无设备行为。
- 安装说明：`.agents/plans/m4/play-audio-join/apply.py` 只允许写入 `.agents/tmp/m4-play-audio-join/` 下的私有目标，并生成 `apply-manifest.json`。

## 验证

- `pwsh -File .agents/tmp/m4-play-audio-join/run-join.ps1`：18 项全部 PASS，覆盖 S1–S8、T01–T10。
- `python .agents/plans/m4/play-audio-join/apply.py --with-player`：复制 154 个文件并生成清单。
- 从 `Applied/Candidate/` 再次运行 `dotnet run --project .../M4AudioJoin.csproj`：18 项全部 PASS。
- `verification.json` 明确记录：未制作最终音频、未接 Unity 场景、未进行真实声卡听感。

## 限制和后续

- 当前是可接规则和离线回放夹具，不是正式 Unity 音频实现；未修改 `Campaign.exe`、`Assembly-CSharp.dll`、设置或角色档。
- 没有最终原创 BGM、没有重新制作已有八个 CombatAudio 音色；需要后续在新副本接线后再做有声/无声回放和真人试听。
- 真人验收记录仍由 `m4-human-acceptance` 的人工表填写，自动 PASS 不能替代听感和完整流程结论。
