# 六款伤害数字版 · 第四章复拍与离线对照

2026-12-28，基于 `PolishFilm/film.py`、`PolishReview/review.py` 旧稿只读。复拍需要 `.agents/tmp/polish-build/run-polish03` 已完成 `validated.json`，使用构建组核对的 `raw.sha256` 文件摘要，独立 Player 副本、合成档、自动输入。`film.py prepare` 通过；预演 `polish-join03/preview-rzhzoypb/Project` 268 份 C# 与复拍驱动在 `polish-film/preflight03-3f1__ozc` 预编译通过，非实机。`PolishDigitCard/六套伤害数字.png` 最终设计预览 1604×774、`8865d15143bc782da1ac6cc9cfc90ecd38d7392fa9b4c2f9b19401942e9eff51`，已核验。

项目根目录执行，所有路径相对 `D:/dnf`，`<raw>`、`<film>`、`<studio>`、`<qa>` 需替换为实际摘要、实际采集目录：

1. `python -B -X utf8 .agents/plans/p4/solo/PolishFilm/film.py capture .agents/tmp/polish-build/run-polish03 <raw>`
2. `python -B -X utf8 .agents/plans/p4/solo/PolishFilm/film.py evidence <film>`；完毕通知龙和构建组第四章 take 的路径，核对 `hit-pair.png` 与 `report.json`。
3. `python -B -X utf8 .agents/plans/p4/solo/PolishFilm/film.py movie <film>`；核验全程 1,676 帧 H.264 / AAC，按本次事件回混原声。
4. `python -B -X utf8 .agents/plans/p4/solo/PolishReview/review03.py <film> <studio> <qa>` 仅临时输出，确认「破势数字对照」「三套伤害数字」「数字起落」等细部位置、练习接帧和媒体链接。复核后追加 `--publish` 生成一次 `Builds/暮铃镇-画面精修对照-<上海时间>/`。入口 `实机对照.html`，同目录有同步对照、完整战斗、设计预览等。

三组 raw 须与 `validated.json` 和 `film/verified.json` 相同。旧版跳字按真实耗时前进，跨版本只比较字形与位置。统一交接由龙协调；token 用量或压缩阈值不可读取，无法精确判断 90%。
