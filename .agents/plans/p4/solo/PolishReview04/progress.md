# 第四版 · 画面精修实机对照

沿用 `PolishReview` 对齐同一破势、连段和首战场景的逻辑。第四版 `review04.py` 独立生成页面，保留原图及 60 fps 同步对照。新稿核验 `PolishJoin04/SHA256SUMS` `08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916`、`run-polish04` 的 `validated.json`、`digits.json`、三份同版实拍与各自证据清单。设计附图独立标记为非实机截图；来源 `PolishCard04/六套伤害数字-负字距对照.png`，1760×970，普通步进 14 → 11 像素、破势 17 → 13 像素。已读回图稿并核对生成时使用的前后两版 C# 字距与字形摘要。

根目录运行：`python -B -X utf8 .agents/plans/p4/solo/PolishReview04/review04.py <polish-film04/take-...> <polish-studio04/take-...> <polish-qa04/trial-...>`。三个参数使用 `.agents/tmp/` 下真实目录，需第四章 `movie`、练习 `render`、首战 `verify` 全部结束。预演输出 `.agents/tmp/polish-review04/review-*/site/`；目视检查后用 `python -B -X utf8 .agents/plans/p4/solo/PolishReview04/review04.py --publish <同一预演目录/report.json>` 按原文件发布，避免重新转码。仅使用隔离实拍，不修改其他组、游戏包、用户存档与历史成品。token 用量或压缩阈值不可读取，无法精确判断 90%；阶段交接由主会话汇总。
