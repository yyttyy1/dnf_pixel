# 第六版 · 第四章实录

独占 `PolishCapture06` 和 `.agents/tmp/polish-film06`。`film06.py` 调用固定摘要的第五版采集与校验工具；只改自动输入驱动的南门流程。出生 `(720,716)`，离门、向下走到传送页、松开方向键，再按确认；记录每次进门和确认次数。不直接调用战斗或传送接口。只使用第 4 章合成档的私有副本、独立 Unity 身份和独立本地目录。

已核旧版最后一次预演 `polish-film05/preview-966f5zlu` 有 34 张原图，跑完 1,696 帧，正常保存退出。`python -B -X utf8 .agents/plans/p4/solo/PolishCapture06/film06.py prepare` 通过。基于 05 源的驱动兼容性预检 `polish-film06/preflight-3c93gyv4` 编译 269 份源码通过；该次为老出生点的纯编译，不代表第六版实测。

2026-12-28 补核：`polish-film06/preview-wit8b7mo` 为出生点 648 的旧预演，D3D11、34 张抽帧、1,696 帧状态均齐，16 个模拟和 HUD 字段与基线逐帧相同，正常存档退出。输入驱动先 `Go("STEP")` 再 `Press(Z)`，此前误查 `ROUTE adapter=Z`；`check_portals` 已按顺序核查每组离圈、进圈、选关和同帧 `STEP adapter=Z`，四次出发、四次交付和一次选路共九组通过。仅测试日志记录输入键，不在游戏内提示。三阶段图单独输出 `polish-film06/verification-bav2my4p/stages.png`。去提示合流 `preview-umbwt31h` 与正式帧驱动在 `polish-film06/preflight-q_rihmhp` 离线编译 272 份源码、来源清单和出生点 716 断言通过。按钮修正后须用同版 raw 正式实拍，不沿用旧测证据。

后续操作使用同一脚本，将 `prepare` 替换为：

1. `preview .agents/tmp/polish-join06/preview-...`：第六版源码和旧版资源的隔离预演，抽检 34 帧。
2. `capture <raw.sha256 文件本身的 SHA-256>`：只接受 `run-polish06/validated.json` 已核准内容。
3. `evidence .agents/tmp/polish-film06/take-...`：核对 1,696 帧战斗状态、三套 HUD、暂停、连击、红圈、封墙和回刻。将 `evidence.sha256` 路径与摘要交构建组。
4. `movie .agents/tmp/polish-film06/take-...`：用当前游戏素材按帧回混声音，导出 `film/battle.mp4`，全片解码核对原速、九帧实机画面及音频。正式结果以 `film/verified.json` 为准。

token 用量或压缩阈值不可读取，无法精确判断 90%；主会话统一交接。
