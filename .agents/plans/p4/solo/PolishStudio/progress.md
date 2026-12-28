# 剑士动作精修 · 隔离复拍

2026-12-28 上海。以 `BattleStudio/Studio.cs` 的合成档、练习配置、按键时钟与镜头为准。旧版证据 `.agents/tmp/p4-battlestudio/take-ka1ocnur/evidence.sha256` 摘要 `c266513f0678e6b0ff013b676d921f0cb8fa9bffd925992efc37429f7e736b6f`。

运行 `python -B -X utf8 .agents/plans/p4/solo/PolishStudio/studio.py prepare .agents/tmp/polish-join/preview-6_tw11eg/overlay`，以预合流源码和原独立 Player 引用离线编译 264 份 C# 通过，见 `.agents/tmp/polish-studio/compile-ij2xq9f5`。练习模式在画完背景、角色及脚影后即返回，若保留敌人渲染器则报错；遮挡剪影不参与练习。目前该项仅为编译，未启动游戏。

1. 收到冻结包和 `raw.sha256` 文件摘要后在项目根目录执行 `python -B -X utf8 .agents/plans/p4/solo/PolishStudio/studio.py capture .agents/tmp/polish-build/run-polish01 <摘要>`。取报告中的 `take-...`。原始记录均保留。
2. `python -B -X utf8 .agents/plans/p4/solo/PolishStudio/studio.py render .agents/tmp/polish-studio/<take>` 逐行对照旧版模拟状态，左右两处 0 基第 44 和 348 帧需是 `cut 15, bend=True, None, step=2, tick=27`，前接 15，后接 16。核对 `review/cross-transitions.png` 和 `review/weapon-change.png`，后者取两版关闭刀光的追斩、破势片段。
3. 同 `render` 命令追加 `--movies`，输出原速和 1/3 倍速对比，解码复核并封存证据。采集为自动输入，不等同真人体验。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组仅在独占范围留档，交接由主协调汇总。
