# 剑士战斗三案 · 离线合流

2026-12-28 上海，`D:/dnf`，`master` 基准 `9a42861f`。冻结清单 [SHA256SUMS](SHA256SUMS) 的 SHA-256：`7c7603693d66f510d6dbff93aa211365ff52809721b75d0c547dbc9bb36ad185`。已通知龙、`battle_preflight`。构建以此版为准。只读父本 `.agents/tmp/p4-townbuild/run-town02/Project`；同目录上层 `inputs.sha256` 的摘要为 `db7db0a47041fa2423bd307900cb2d959c6d806bf1f60e4bc58d07e7b57ba052`。

[overlay/](overlay/) 内 21 件，7 份替换、7 份新增 C# 和对应 7 份 `.cs.meta`。按 `BattleLook`、`BattleHud`、`BattleMotion`、`BattleAnchor` 原稿逐字节合流，新脚本按路径固定 GUID。`LayeredHeroSprites.cs` 是动作组确认的 `586589dc212322a256e21c3c89fab8160c4fe0d4ce2089a4d5196639c5bc8238`。只改变表现，剑士战斗比例 `0.68`，同步影子、风环与受击/格挡表现。普通剑士战斗右上 A 熔金双仪、B 苔灯旅团、C 霓虹断层，仅本次启动有效。1280×720 虚拟坐标按钮中心 `(1080,68)`、`(1128,68)`、`(1176,68)`，暂停 `(1234,68)`。试炼、练习与召唤保留独立 HUD。

在项目根目录运行 `python -B -X utf8 .agents/plans/p4/solo/BattleJoin/join.py <动作>`：

- `check` 已核对全部 21 件、替换基准 [base.sha256](base.sha256)、差异 [changes.diff](changes.diff) 和新增 GUID。两份附表摘要依次为 `cf29515e71b70680a2ad999ba4f2ec2868c1a6133da4dc9e5ea17c4ba61aaa78`、`836dfb9d56a4ce3da1c1d53b16aef301e6cd8f99173dbdc28620805384b5d2ee`。
- `replay` 依据原组脚本与父本复建至独立目录，`.agents/tmp/p4-battlejoin/replay-y76ogq94/` 与冻结清单 21/21 一致。
- `compile` 可在独立目录以原 Windows Player 响应文件、编译器、引用及宏离线重编。冻结时已执行同一路径，`.agents/tmp/p4-battlejoin/freeze-wlunhkbq/report.json` 记录 255 + 7 = 262 份 C#，退出码 0，`compile.log` 为空。此轮使用最终动作，早期 `preview-yxcuhgow` 仅供对照。勿重复 `freeze`。

下游只向父本独立副本叠加 `overlay/Assets`。回退可从父本重新复制，或按 `base.sha256` 还原七件、移除本次新增的七对文件。未启动 Unity 或 Player，实机须复核标准袖与长袖的左右层序、握柄与刀光锚点、三案切换及提示覆盖。token 用量或压缩阈值不可读取，无法精确判断 90%。本组只在独占区留档，项目交接由龙汇总。
