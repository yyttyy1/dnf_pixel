# 暮铃镇 · 剑士战斗精修 Win64 构建

2026-12-28，上海。独占 `.agents/tmp/polish-build/run-polish05` 和 `PolishBuild05/`。只读复用无 Unity 锁、尚未接入改稿的 `run-polish03` 预备工程，核对 `run-battle01` 初始工程清单摘要 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f` 和原包清单摘要 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`。私有目录独立拷贝，不共用可写文件，不打开玩家存档。

`combat.py` 复用六套数字版的构建、IL、导入着色器、封包和复原检查。以第四版 `PolishJoin04/SHA256SUMS` 摘要 `08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916` 为差异基线，检查第五版只包含约定的战斗改动。原始项目 1,583 件通过，Unity 2022.3.62f3，离线依赖 19 包 6,443 件；本地预演指南覆盖 P → X 数字切换和 B → X 三次进入随机道具。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishBuild05/combat.py prepare run-polish05
```

构建只使用定稿的 `PolishJoin05/SHA256SUMS` 摘要。`validated.json` 及 `digits.json` 通过后交付同版实录组，`restored.json` 通过且 `polish-film05` 已交回同版隔离实拍证据后，才可向 `Builds/` 新建本地可玩包。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由龙汇总。
