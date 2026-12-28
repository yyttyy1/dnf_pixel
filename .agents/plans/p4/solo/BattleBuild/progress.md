# 暮铃镇 · 战斗三案（剑士单机 Win64）

2026-12-28 上海，`D:/dnf`。只读 `.agents/tmp/p4-townbuild/run-town02`，父本 `inputs.sha256` 摘要 `db7db0a47041fa2423bd307900cb2d959c6d806bf1f60e4bc58d07e7b57ba052`、`raw.sha256` 摘要 `7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742`。

`python -B -X utf8 .agents/plans/p4/solo/BattleBuild/battle.py prepare run-battle01` 已完成。`.agents/tmp/p4-battlebuild/run-battle01/Project` 独立副本 1,569 件输入一致，原十页、五景、剑士入口通过。19 项离线依赖、6,443 个文件核验通过，`pkgs.sha256` 摘要 `a4f67e8ff17a7c7940f5ab0819058b5f97aef6fb4d2d208e6921570a9bf5c4f1`。私有导入缓存 5,040 件，排除 Bee、进程锁、包管理器及旧编译程序集。三份玩家说明已在 `guide-cl_zznl5` 试生成，待按冻结版本复核。

2026-12-28 上海 14:53，龙确认 BattleJoin 后执行 `build run-battle01 --approved 7c7603693d66f510d6dbff93aa211365ff52809721b75d0c547dbc9bb36ad185`。21 项合流，1,583 件工程输入，Unity Win64 构建成功。`validated.json` 已回读；战斗三案、十页、五景、174 纹理和六份 RGBA 通过。已通知龙从 `Project/Builds/Campaign` 隔离采集，`raw.sha256` 文件摘要 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`。

`restore run-battle01` 通过。`source.zip` 8,032 件，SHA-256 `c7e8864008c288e395f0e9abaf54385cc87902b5ec83d2ede3570c3be72f7b4e`，实解压至 `restore-7asqvr2n`，工程和依赖均匹配，见 `restored.json`。本组未运行 Player、未发布。仅在龙确认实拍并通知发布后才使用 `publish run-battle01 --approved <同摘要> --qa <实拍 take 目录>`。

2026-12-28 上海 15:05，龙验收实拍 `take-2zhxyk8_` 后已按上述命令生成本地可试玩预览 `Builds/暮铃镇-剑士单机版-20261228-150431-战斗三案/Player/Campaign.exe`。实拍副本与 Win64 原件 137 项已逐件核过，差异限于隔离身份及采集驱动。本地预览采用原件加三份说明，暂存目录、ZIP 和解压目录各 140 项通过。ZIP 102,793,014 字节，SHA-256 `d05ec467789634c660eed37ce5afb20fba3432931832ee1870ce01c4e2afdad3`。见 [verification.json](proof/run-battle01/verification.json)；仅本地预览，未对外发布。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组只写独占范围，项目交接由龙汇总。
