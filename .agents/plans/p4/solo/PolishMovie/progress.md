# 暮铃镇 · 连续实机影片

2026-12-28 上海，制作入口 `movie.py`。仅在 `.agents/tmp/polish-movie/` 内生成独立 `encode-*` 工作目录；正式输出按上海时间新建 `Builds/暮铃镇-实机流程-yyyyMMdd-HHmmss/暮铃镇-剑士实机流程.mp4`。不修改游戏、既有录像和存档。

`python -B -X utf8 .agents/plans/p4/solo/PolishMovie/movie.py .agents/tmp/polish-flow/take-实际目录` 为预演；按需接第二个 take 路径。完整采集在同一局含换装流程时仅需一个参数。最终版追加 `--publish run-polish03实际raw.sha256文件摘要`，脚本验证 raw、inputs、采集证据、连续帧号、退出状态与音源后发布。附加第四章如有需求可另加 `--chapter4 .agents/tmp/polish-film/take-实际目录`。

1280×720 60 Hz 逐帧 framebuffer，原速全片，保留 UI；H.264 yuv420p、BT.709、AAC 48 kHz 双声道。用本局 `audio.tsv` 对照构建清单内原创 WAV 离线重放游戏原声，不录声卡。解码核验每帧和音频 PTS、整片帧数和音频长度、黑帧与峰值，抽查菜单和切点前后与命中画面。报告与缩略图为 `report.json` 和 `decoded.jpg`，按 `evidence.sha256` 归档。

双段拼接自检 `.agents/tmp/polish-movie/test-vw__7l_p/`：仅以旧版战斗结尾 74 帧重复一次做技术自检，无正式发布。验证 148 帧、118400 个双声道采样时刻、14 处源图对照通过。待首战预演及最终版 raw。token 用量或压缩阈值不可读取，无法精确判断 90%。项目交接由龙汇总。
