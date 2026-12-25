# F3 v02 · S1 三图复核 · 2026-12-25

13:57 上海｜复核旧输入清单，仅 S1 教学、抛石组合、哨塔侧路三张 PNG 变化。只在 v02 刷新合成与证据，沿用 F3/manifest.json、F3/atlas/ 和原合成算法。先复原 13 个场景图层，再核对整图及变化位置。原始 v01 留存。

14:04 上海｜复核完成，待主会话评审。按 `S1/manifest.json` 将 13 个独立图层按 10、10、11 层分别复合，逐像素等于最终 `S1/preview/battle_mountain{,_pair,_sentry}.png`。重新叠加 E1 冲撞、E2 飞石、E3 右向撞墙与预警，三个原尺寸合成比 v01 分别变化 1916、1916、1691 像素，均在 y=400…411，覆盖角色与特效的全不透明前景变化为 0。已阅[三景彩色与灰度原寸对照](review/s1.png)及[更新后的六格图](review/contacts.png)：三类警示与墙侧标记可见。

- 原寸合成：[教学](review/watcher_charge.png)、[组合](review/thrower_stone.png)、[侧路](review/sentry.png)。[原速](review/native.apng)及[慢放](review/slow.apng)仅重算 S1 两格，S2 保持原判定演示；每份 61 个编码帧（相同采样合并），逐帧像素、帧时长及总长 1600 / 4800 ms 复核通过。
- 通过同一算法重算后，[范围标尺](../review/range.png)、[颜色通道压力图](../review/shapes.png)与 v01 无像素差别，直接沿用。[原图集与时序](../manifest.json)未变，几何检查数据引用 v01，S2 单图与邻帧亦沿用。未接入 Unity。
- [复核结果](audit.json)的 `inputSha256`、`outputSha256` 以项目根为准，`sceneRecheck` 列比较结果。复现：`python -B .agents/art/production-v1/F3/v02/compose.py`；本地 Python/Pillow，无费用。只写 v02；未改其他包或 Git。token 用量或压缩阈值不可读取，无法精确判断 90%；交接由主会话统一维护。
