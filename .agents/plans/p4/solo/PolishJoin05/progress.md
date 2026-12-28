# 暮铃镇 · 战斗第五版合流

2026-12-28（上海），`D:/dnf`。独占 `PolishJoin05/` 与 `.agents/tmp/polish-join05/`；原有第四版和父本只读，未操作真实存档、巡检或 Git 提交。

- 用户要求减少战斗提示、改善 Boss 预警、红圈和连击。基准 `PolishJoin04/SHA256SUMS` SHA-256 `08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916`，已核对 37 件。保留六套负字距外观和商城、角色存储，不改技能判定和战斗数值。
- `PolishSignals05` 的 `FightNotices.cs` 保留原 `NoticeReport`，`PolishCombo05` 只改该方法并新增 `ComboArt.cs` 及 `.meta`。合流时分别校验两组的未改范围，替换方法并移除无调用的旧画框 `NoticePlate`。`PolishRed05/CombatSliceView.cs` 的 `RedRing` 供 `PolishBossFx05/CourtCues.cs` 共用。三件替换、两件新增，其他 34 件字节不变。六个分支输入见 `branches.sha256`，清单摘要 `42444309eb4591e1e694906903d7afed2ded08329b715271f0b4c2ae90fc0b1b`。
- 预演 `.agents/tmp/polish-join05/preview-2_lakcap/Project/` 已提供给采集组。只代表开发中画面，定稿另调表盘刻度、亮铰链和红圈颜色。正式实拍须认正式构建的 `raw.sha256`。
- 定稿独立运行时编译 `.agents/tmp/polish-join05/freeze-bdjv0ulr/report.json`，Unity 2022.3.62f3 Win64 Roslyn 269 份源文件、退出 0、编译日志为空。相对 `run-battle01` 替换 22 个 C#、新增 7 个 C#，正式程序集哈希 `42d35841c02a4378833a5b610f460483d15f207087f57d5802017387562b010d` 指本次预编译产物，非成品 Player。
- 冻结清单 `SHA256SUMS` 为 `da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15`，全部 39 件和差异清单已读回。`freeze-bdjv0ulr/Project` 隔离工程 1,600 件 `inputs.sha256` 摘要 `69f6a0a4c7e8149b645a803dad279eb395438c18ac7967665ab18f3395a45f6e`，运行时 583 项 `runtime.sha256` 摘要 `a24999270981d4e9c7b5a2a83aebde8fd19eace10eeccb3997e8c3e1a1925a06`。已通知协调、构建、录制。录制组反馈预演 1,696 帧，取图 `.agents/tmp/polish-film05/preview-d6tsgd2o/frame-1010.png`；正式结果由构建与录制组另记。
- 从根目录复核：`python -B -X utf8 .agents/plans/p4/solo/PolishJoin05/join.py check --approved 42444309eb4591e1e694906903d7afed2ded08329b715271f0b4c2ae90fc0b1b`。冻结操作拒绝覆盖历史版本。

token 用量或压缩阈值不可读取，无法精确判断 90%；统一阶段记录由协调组保存。
