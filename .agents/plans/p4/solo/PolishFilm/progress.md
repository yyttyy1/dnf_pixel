# 守晷人复拍 · 已准备

2026-12-28 上海，`D:/dnf`。本组只写 `PolishFilm/` 和 `.agents/tmp/polish-film/`。已核对旧版 `take-2zhxyk8_` 第 142 帧为第 2083.337 ms，向左破势 `strike`，两目标合计扣 460。构建组确认 `polish-build/run-polishNN/` 契约，动作和 HUD 组确认采集锚点与 4 个点击坐标。

`film.py prepare` 通过；预检 `preflight-vg3am71k/film/` 仅为上一版 `run-battle01` 原始帧离线试编码和原声事件回混，以检验新片长，未运行任何 Player。旧版原始 #20–1695 共 1676 帧，60 fps，解码音频 1,340,800 样本，九处对时通过。不要将预检目录当新版。

补查历史 `take-2zhxyk8_/M4Game.cs:101` 的 `world.Frame` 已切 `Time.deltaTime`，但下一行 `TickReport` 仍为 `Time.unscaledDeltaTime`。本次只在 QA 复制件把 `TickReport` 切到与战斗输入相同的 `Time.deltaTime`，监测第四战每帧 60 Hz，输出 #142 周围 `POLISH_CLOCK` 样本到 `game.log` 和 `report.json`。新旧正式程序仍同用 `Time.unscaledDeltaTime`。`clock-check-qodztd0y` 以旧工程 262 个 C# 源预编译通过，逐字比对 QA M4Game 仅差这段时钟和监测。`visual_review` 已确认同位对照只看命中位置、遮挡和分层，不把旧版提示停留时间与同屏数字数目视为可直接比较的时序数据。

等龙发新包地址及 `raw.sha256` 文件摘要后依次执行（均以 `python -B -X utf8 .agents/plans/p4/solo/PolishFilm/film.py` 为命令前缀）：

1. `capture .agents/tmp/polish-build/run-polishNN <raw.sha256文件摘要>`：使用同一按键、合成 `profile-readc4`、隔离身份及 QA 副本，后台 Win64 D3D11 1280×720；记录输出 `take-*` 路径。
2. `evidence .agents/tmp/polish-film/take-*`：传入实际目录名。验证构建、胜利、暂停与切换；逐帧比较两版战斗状态、位置、朝向、血量、连击、预警、结算及界面切换时序。提供 `hit.png`、`hit-pair.png`、`adjacent.png`、`stills/`、`report.json`、`evidence.sha256` 给龙、打包和对照组。对照每组左旧右新。
3. `movie .agents/tmp/polish-film/take-*`：使用本次构建内音频事件回混，产出 `film/battle.mp4`、`film/verified.json`，完整保留 #20 之后从开场到胜利的画面。影片单独验收，早期打包证据独立冻结。

未启动巡检、Unity 编辑器，未写用户档或成品。token 用量或压缩阈值不可读取，无法精确判断 90%；统一交接由龙负责。
