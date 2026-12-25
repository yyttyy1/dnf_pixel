# H7 · 2026-12-25 · v01 已交，待用户确认

仅 315 ms 一张。首看 `review/compare.png`、`review/native.png`、`review/assembly.png`，局部 `review/edges.png`，真透明 `pixel/315.png`，完整件 `pixel/`、可见蒙版 `pixel/masks/`。读数接口 `scale.json`、`poses/anchors.json`、`palette.csv`，制作方法与耗时见 `README.md`。

在 D:/dnf 运行 `python -B .agents/art/swordsman/2026-12-25/H7/source/check.py` 已成功，检查上游和图件哈希、五件和蒙版独立读回；原尺寸 256×192，合成逐字节一致，实测 7 个锚最大误差 0.4662 px。已看白模/色稿/清稿、局部、深浅底以及分件试合。两握均在柄上，刀线 y=135。用户尚未确认造型与动作；不扩帧、不入库、不改共享源和 Git。仅本目录可写，主会话统一维护外部交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
