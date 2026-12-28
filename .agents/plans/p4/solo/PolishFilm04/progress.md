# 第四版 · 破势遮挡与伤害数字复拍

`film04.py` 固定引用 `PolishFilm/film.py` 原工具摘要，独立输出到 `.agents/tmp/polish-film04/take-*/`。采集限 `run-polish04` 已验证的 raw 与同批源码，不改原包、用户身份、真实存档或既有证据。核对旧战斗的 1,696 帧全部模拟状态与输入节奏；固定 #142 破势合计 460 伤害，#782、#1002、#1338 分别为 A、B、C 界面的 62 点普攻，另取命中后 8 帧检查字形。原版跳字使用的时钟不同，不直接比较旧片数字驻留帧数。

`python -B -X utf8 .agents/plans/p4/solo/PolishFilm04/film04.py prepare` 已通过。依次改用 `capture <raw.sha256 文件摘要>`、`evidence <take 绝对或相对路径>`、`movie <take 路径>`。证据先交构建组；再在同一 take 下 `film/` 导出原声事件回混的 #20 至 #1695 录像，校验视频时间戳、九处画面对时和声音。
