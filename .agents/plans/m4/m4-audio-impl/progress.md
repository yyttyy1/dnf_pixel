# m4-audio-impl 进度

## 2026-12-25

- 状态：已交付隔离候选，未接入正式工程。
- 基线：`.agents/backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip`，已解压到 `.agents/tmp/m4-m4-audio-impl/Player/`；原 ZIP、旧包和玩家档未改。
- 实现：`.agents/tmp/m4-m4-audio-impl/Candidate/Program.cs`、`M4AudioCandidate.csproj`、`run-candidate.ps1`。
- 验证命令：`dotnet run --project .agents/tmp/m4-m4-audio-impl/Candidate/M4AudioCandidate.csproj`。
- 验证结果：`M4 audio candidate checks: PASS`；覆盖 S1 的混音/预览取消/保存重读、T01 的预警去重和 BGM 让位、T09 的静音丢弃、T10 的暂停/失焦/无设备/场景切换子集。
- 限制：没有 Unity 场景接线、没有真实声卡听感、没有最终原创 BGM、没有重做 `CombatAudio` 的八个音色；这些保留给后续唯一 `play-audio-join` 汇合组。用户的真人验收仍需单独记录。
