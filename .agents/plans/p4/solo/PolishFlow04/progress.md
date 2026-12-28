# 暮铃镇 · 六套伤害数字，双关卡连续实机流程

仅用独立 Win64 副本，隔离 QA 身份、进度和个人设置，复用 `PolishFlow/Flow.cs` 和 `PolishLookQA/Look.cs`。角色从 1 级 0 金开始，沿镇中南街、南门、山道至巡山偶，首胜取得 30 金，商店预览和随机开包，领取后手动启用，再进碎石坡、第二次结算、回镇、核查存档。全程按游戏输入接口操作，固定捕获时钟 60 Hz，并在界面绘制后读回完整 1280×720 RGB24 帧，与游戏音效事件使用同一 Unity 帧号。音乐与效果由本轮原始事件和构建内原声 WAV 以 48 kHz 回混。保留游戏 UI，不剪切、不换片、不强制开包款式。

`python -B -X utf8 .agents/plans/p4/solo/PolishFlow04/record.py <validated.json 中 raw.sha256 摘要> --source run-polish04`。后续第五版指定 `run-polish05`，两次独立录制，按上海时间分别新建交付目录。若只需重试编码，使用 `python -B -X utf8 .agents/plans/p4/solo/PolishMovie/movie.py .agents/tmp/polish-flow/take-... --publish <同一摘要>`。无损采集独立 `take-*`，复核输入清单、成品与 QA 副本，保留 `report.json`、逐帧事件、`evidence.sha256`；编码和解码报告在 `.agents/tmp/polish-movie/encode-*/`。

由 `Pipe.cs` 在 QA 进程内向隐藏的本机 FFmpeg 写 RGB24，原始方向，`libx264rgb` 无损，不覆盖。原图每 120 帧保存 SHA-256，逐帧解码核对时间戳和帧数，并比对所存像素哈希。输出 H.264 yuv420p / AAC 48 kHz 双声道，逐帧解码检查画面与声音 PTS、长度与峰值，重点抽取进度切换、命中、结算等画面与原图比较，两次战斗胜利音效必须与结算同帧。

2026-12-28 上海：`probe.py` 仅在既有第一版隔离玩家副本加第三版预演源码做 I/O 测试，无正式发布。`.agents/tmp/polish-flow04/preview-xvnudh09` 为旧字距预演，2,819 帧、星裂、第二战 186 帧显示伤害数字；原始 7.79 GB 压至 70,382,352 字节，24 处像素哈希一致。`probe-encode-qs89gwbv/flow.mp4` 完整解码 46.983 秒，43 个音效事件，回混时差 0 ms，解码峰值 −10.481 dBFS，129 处抽帧与原图一致。第四版待新清单。
