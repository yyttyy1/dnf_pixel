# 第四版 · 首战、鼠标与首章结算回归

2026-12-28 上海，`D:/dnf`，`master`。独占 `PolishQA04/` 和 `.agents/tmp/polish-qa04/`。未修改用户档、游戏包、旧证据或 Git。入口固定到 `run-polish04/`，需由构建组提供该包的 `raw.sha256` 摘要。通过独立窗口、身份和存档副本自动输入，非人工手感测试。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/verify.py <raw摘要>
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/pointer.py .agents/tmp/polish-qa04/<trial目录> <raw摘要>
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/pointer.py .agents/tmp/polish-qa04/<trial目录> <raw摘要> --rewards
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/measure.py .agents/tmp/polish-qa04/<trial目录>
```

- 核对原 `PolishQA` 两入口摘要和本包 268 份运行时源码、`ArtDigits.cs` 第四版摘要后，在私有副本运行已有首战及重启检查。重开后比对原档全部文件，再确认后续两项共用该次 `trial` 的驱动和原包。
- 鼠标检查以窗口进程与句柄为限。首章后续从首胜独立档副本出发，验收 02、03、04 三场首胜、关键进度及首领双排八格奖励的图标、标签、物品名三个区域实拍像素，之后人工阅图确认。
- 另以 `fresh-hit-9.png` 的默认款晷刻 `−24`、`14` 为样本，读取原生 1280 × 720 实机深色描边。只在战斗逻辑时间、动作和槽位一致时比较。基线为 `polish-qa/trial-n410d443`，原包 `6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007`；C1-01 2633ms，X/17，76 HP。原描边宽高分别为 48×22、35×24 像素。

## 第五版补测

协调组追加 `run-polish05` 首战、首章 Boss 预警及主动敲钟回归。独立结果存 `polish-qa04/fifth/`。四、五版后续分支仅用 `PolishLookQA/fast.py` 复用该次隔离测试副本的只读纹理，校验新旧身份不同、程序集相同，运行后核对原包及副本。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/fifth.py <五版raw摘要>
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/fifth.py <五版raw摘要> --boss .agents/tmp/polish-qa04/fifth/<trial目录>
python -B -X utf8 .agents/plans/p4/solo/PolishQA04/fifth.py <五版raw摘要> --boss .agents/tmp/polish-qa04/fifth/<trial目录> --clock
```

- `fifth.py` 的常规路线通过实际 `GateBellStep` 状态检测引导、锁定、震倒三图，以 `FText` 监听 117–217 高度、中心 x 在 240–1040 的提示，不允许旧中央攻略和逐怪出招文字。按常规首领蓄力时间采早、中、晚三图。钟楼独立路线在过 03 后交勘察前从南门选择修复并确认，检查 `Z 敲钟` 仅在可打断期间出现，按下后消耗次数并使守门人硬直 1800ms。
- `fifth.py --compile-only .agents/tmp/polish-join05/preview-2_lakcap` 联合编译预演源码 269 份与 `clock/Clock.cs` 片段，见 `.agents/tmp/polish-qa04/fifth/compile-kp7wvw1k/`。`rehearse.py .agents/tmp/polish-qa04/fifth/compile-kp7wvw1k clock` 用 `trial-n410d443` 的既有隔离资源和首胜档副本预演 `rehearse-clock-nx9tn6i5`：C1-04 883ms 出现 Z 敲钟，917ms 消耗后首领震倒 1800ms，3 胜无重试，2073 个 HUD 重绘，9 级 120 金。该次代码是开发版，资源为旧版；仅证明采集流程，不能代替正式包结果。

token 用量或压缩阈值不可读取，无法精确判断 90%；整体交接和项目记录由主会话汇总。
