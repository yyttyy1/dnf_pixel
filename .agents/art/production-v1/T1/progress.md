# T1 · 2026-12-25（上海）· 工具已交，动作待审

仅写 `D:/dnf/.agents/art/production-v1/T1/`。从工程根运行 `python -X utf8 -B .agents/art/production-v1/T1/check.py verify` 退出 0。脚本、选帧依据、T2 清单约定及全部回放见 [README.md](README.md)。

- [正例](samples/good/manifest.json) 通过；[反例](samples/bad/manifest.json) 11 条报警，包含帧序、边缘、脚底、握点、段长。另验等总长错段：520 ms 但 250 ms 命中会被拦截。T2 可直接读这两份清单，缺图反例由 T2 在其包内另做。
- [横斩 188bedc](reports/attack-v03/report.json) 29 个定时姿势，200/140/180 ms，命中 249 ms，原速 520、慢放 2080 ms。用 H3 同指纹回读的主视坐标检查握点和脚底。未复核三维遮挡，未验 v04。人工复看 210、315–328 ms 的刀身与手部读感。
- [走路](reports/walk-v3/report.json) 4×110 ms，原速 440、慢放 1760 ms。采样支撑点漂移 ≤0.000022 px；若静帧直接挂在连续根上，上限 31.9 px/帧，保留警告。
- 四组 APNG 回读像素及停留时间一致，已查看四张邻帧图。工具结果不代表正式像素、清稿、换装或实机通过。无新增服务费用；未操作 Git 或正式工程。主会话接收报告及安排后续。token 用量或压缩阈值不可读取，无法精确判断 90%；本包记录限于 T1，统一交接由主会话维护。
