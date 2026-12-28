# 第四版 · 左右练习室复拍

`studio04.py` 使用脚本摘要固定的 `PolishStudio/studio.py` 和独立 `run-polish04` 输出根 `.agents/tmp/polish-studio04/take-*/`。`prepare` 通过。以 `python -B -X utf8 .agents/plans/p4/solo/PolishStudio04/studio04.py capture <raw.sha256 文件摘要>` 采集两趟各 390 帧，第二趟关闭刀光。随后同工具执行 `render <take 路径>`，含录像解码及证据清单。要求左右 #44、#348 与旧版模拟数据一致，过渡为 `cut 15` 到 `cut 15` 再到 `cut 16`，不再插入 `combatIdle`。
