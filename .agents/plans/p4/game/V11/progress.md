# V11 · J34 游戏本体开发副本

2026-12-27 上海，`D:/dnf`。只读输入 `T=.agents/tmp/p4-game-v11` 的 `Project/` 和 `candidate.sha256` 已交 V12。共 1,541 件，清单 SHA-256 `1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf`。离线开发验证，未进入单机打包线或 J35 放行。

[接线脚本](build.py) 从 J34 `a75543b2…` 出发，核对 [输入](inputs.sha256) 中 P74 joined `ddf3432d…` 至 P78 p74 `ae14c2e6…` 的非开发合体增量。这层已含 P23、P32、P24–28、P38 与单人终局，无需再装。保留 J34 的预警图释放顺序和幂等保护，先判已释放再清理精英图；保留桥钟修复后的交付提示。其余 J34 的设置、迁档、手记、结算和贴图修补均在基线内。[净差分](evidence/delta.sha256) 修改 37、新增 53，不含动作检查库或 P79 联机层。

剑士 Lv15 挑星、Lv30 远岫，`SwordForms.Lift/Arc`，F/G/H 手装，技能快照沿用入场顺序。四处传闻办结后从裂墙、班表、渡口、星井原址选择引灯匠、脱钩车、引潮贝、校时官；首胜只在当前人物 `unlockedFeatures` 原子写入 `cosmetic.side_hunt.1…4`，不占用主线击杀与奖励。下游从上面 V11 副本起步，不用 P78 开发版覆盖 J34；P80 增量须排除 `j56/lab`，保留 `GuideHud.cs` 的桥钟提示，按需另接 P79。

| 在 T 下的离线实测 | 结果 |
|---|---|
| `compile.rsp`、[编译日志](evidence/compile.txt) | C# 9 非开发编译 235 源通过；仅原 `M4Game` 三处 CS0169。785 GUID、290 Resources、14 Campaign 引用，战役 JSON 和 C# 表及原配置校验通过。 |
| [双职原址](evidence/hunts.txt) `hunts-fn3w1apt` | 309 项，双职各四战，重映射按键、空闲战败、重试、撤回、锁写、重读与重复挑战；回镇再进回响能退至出生点。 |
| [两招各四战](evidence/cross.txt) `cross-632q0j5b`、[打断](evidence/cut.txt) `cut-xrqfygas` | 挑星和远岫首中 12/23 拍；车在 166 开窗，铁壳受远岫实伤 10。两招不冒充破势或铃鸮截令返蓝。 |
| [技能](evidence/sword.txt) `sword-61vim7ql`、[单人六阶段](evidence/solo.txt) `solo-lcyr6hek` | 19,584 项，旧席补学、切回原招、职业限制、边界与消耗通过。两招各装三槽共 6 局，错槽拒绝、失败重试、结局重读均通过。 |
| [手记](evidence/journal.txt) `journal-in6kkpdb` | 双职三路 2,156 项，含改键、追踪、取消、换角、掩码和未完进度。 |
| [双职原配](evidence/dual.csv) `dual-2eq6fkd1/recording/run-seu0vrzm` | 普通、桥、钟各两职，录制和独立回放均到 Lv50 / 76,433 XP；16/14/14 战，各 36 项权益。跳过四场可选战，不装新招，[七份输出](evidence/dual.sha256) 各自与 J26 逐字节一致。 |
| [分层动作](evidence/poses.txt) `poses-q1jawtte` | P32 非开发视图与当前单人终局，[432 对逐拍采样](evidence/poses.csv) 同 P32，命中 12/23 拍、顿帧 12 次；剑士 75,360、召唤 9,360 次显示替身录放。 |
| [原配终局](evidence/map.txt) `map-0nkkm5aw` | 3 名册，双职各 3 构筑，6 次首胜、6 次锁写恢复、6 次再战、12 次练习，网络事件 0。[构筑](evidence/map-builds.csv) 与 [阶段](evidence/map-phases.csv) 同 P78。首次 `map-wllxw6dw` 的 J30 裁剪夹具缺 `OpenLobbySettings`；仅在测试目录取当前 J34 大厅逻辑，按 P74 边界替换显示与本地地址后通过。 |
| `run-e4c30kd1` | 从 V11 的未变文件和 J34 的对应原件另建回退副本，1,488 件逐项相同，清单 SHA-256 `a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78`。 |

在根目录复建与复验，依赖本机 Python、Pillow、Node、.NET 8、已有托管引用和锁定输入。首行会打印全新 `run-*` 路径；将 `$stage` 设为该目录再执行其余命令。校验产物和合成档均在私区。回退创建新副本，旧程序使用对应迁前档，新档独立保留。

```powershell
$pkg = '.agents/plans/p4/game/V11'
python -B -X utf8 -u "$pkg/build.py"
$stage = '.agents/tmp/p4-game-v11/run-替换为实际目录'
foreach ($suite in 'nondev','hunts','cross','cut','sword','solo','journal','map','dual','poses') {
    python -B -X utf8 -u "$pkg/verify.py" $suite --home $stage
    if ($LASTEXITCODE) { throw $suite }
}
python -B -X utf8 -u "$pkg/build.py" --rollback $stage
```

[复验入口](verify.py) 各套分进程取当前候选，按键和显示采样以测试替身驱动。额外 `routes` 扩展矩阵为剑士三构筑 × 三路 × 八分支，原始目录 `routes-pbf84sdo/run-umf3_t2d`；仍在写盘录制，未计入通过数。只有录制和独立回放都结束且 `outputs.sha256` 生成、对照账本和战斗通过后才能判断。

未触碰真实存档、根工程、其他包、Git 或运行 Unity/Player；画面手感、实体联机、C1 之后正式冻结待验。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占区约束在此交接。
