# 剑士动作 · 单人练习镜头

2026-12-28 上海，`D:/dnf`。已用 `run-battle01`，`raw.sha256` 摘要 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`，核对原包 137 件与 262 份 C#。隔离采集结果在 `.agents/tmp/p4-battlestudio/take-ka1ocnur/`。两遍各 390 帧，按键、技能、脚点、朝向与段时钟一致，全程战斗缩放 0.68。复现步骤：

1. `python -B -X utf8 .agents/plans/p4/solo/BattleStudio/capture.py .agents/tmp/p4-battlebuild/run-battle01 <raw.sha256 文件摘要>`。只写 `.agents/tmp/p4-battlestudio/take-*`。复用 WinSword 的私有 QA 身份、隔离用户目录、合成档 `profile-readc4` 和键盘适配器，核对原包和对应 C# 输入。练习条件为第四章首战静止靶、隐藏敌人和 HUD。保留镜头、角色图层、脚点与技能逻辑，普攻命中后转身追斩；两次按相同节拍输入，第二次屏蔽 `WornBook.IsLight` 图层。以 `60 Hz` 采集 `1280×720`，每遍预计 390 帧（6.5 秒），无声。
2. `python -B -X utf8 .agents/plans/p4/solo/BattleStudio/render.py <take 路径>`。对齐 `original-fx` 和 `no-flash` 的 `frames.tsv` 与 `frames.rgb`，检查向右和向左折霞三渡、追斩、破势、普攻的完整动作、停顿、朝向和 0.68 比例，生成两张按脚点对齐的原像素裁切。
3. 查看连帧后同命令加 `--movies`。输出原速全景和 1/3 速度上下对照，均不放大，逐帧解码检查，原始记录与成品写入 `report.json`、`evidence.sha256`。仅在独占目录留片，交龙决定发布位置。画面用于动作验收，自动按键，不能代替正常战斗或真人试玩。

目检 `剑士连帧-原版刀光.png`、`剑士连帧-关闭刀光.png`，追斩前倾、破势抬剑后压身可辨。`review/cross-transitions.png` 按脚点裁切原始 41–46 和 345–350 帧，当前节拍的左右折霞两次均在二渡收招和三渡起手中间闪回一帧斜身持剑待机（0 基 44 和 348），关刀光复现。不是对任意按键节拍的断言。两次 D3D11 采集所有非刀光帧对比，仅第 180 帧 `(800,499)` 的 RGB 蓝通道差 1 级（96 / 95）；`render.py` 按整个样本最多 1 个角色区像素、单通道差 1 级单独记入 `rounding`，不计作可见刀光。

出片 `剑士原速-原版刀光.mp4`（6.5 秒、60 fps）和 `剑士慢放-刀光对照.mp4`（19.5 秒、20 fps）均按原始 390 帧逐帧解码通过，各 17 张比对。105 帧存在可见刀光。`evidence.sha256` 摘要 `c266513f0678e6b0ff013b676d921f0cb8fa9bffd925992efc37429f7e736b6f`。`review/` 为额外核查资料，不在出片清单内。

token 用量或压缩阈值不可读取，无法精确判断 90%。项目总交接由龙汇总。
