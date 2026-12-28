# 暮铃镇 · 实机流程采集

2026-12-28，独占 `PolishFlow/` 与 `.agents/tmp/polish-flow/`；成片由本组调用 `PolishMovie/movie.py` 输出到独立 `Builds/暮铃镇-实机流程-时间戳/`。仅对新建的 Win64 实机隔离副本增加输入适配、统一的捕获时钟和读取帧缓冲、音效、关卡状态的探针。无资源替换、角色预设、修改战斗数值或干预抽取。每个副本独立设置和档案，不打开桌面可见窗口，不修改正式包或用户档。

## 预演

- 首次尝试 `take-iaxeet3g` 停在预置站位，城镇默认步行每秒约 12 逻辑像素。改为录制前通过私有窗口上城镇工具条的跑步按钮（坐标 967,45）切换，再从南街中心沿导引到南门。
- `run-polish01` 上的 `take-okjf6fg7` 完整首战 1,444 帧，24.067 秒。D3D11 1280×720 60 Hz，第一关 100→76 血、5 连击、2 级 30 金，回城背包→街道，正常退出且存档一致。源包 raw.sha256 摘要 `6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007`，采集清单摘要 `646b43ec7595e09868674acb27096735b8222bc930bbbf40bc6e4559a47f1191`。这版不对外交付。
- `preview.py` 使用 `polish-join03/preview-rzhzoypb/Project/` 的 268 份 C#、第一版同一套资产、`PolishLookQA/Look.cs` 的后半程输入和正式帧时钟，稀疏读图，仅验证脚本。`preview-7dsh_2ry`、`preview-6035zl5t` 按相同路径分别开出炽锋、街机，确认 20 金币只扣一次，开包后仍用原款，Z 后启用，第二关 186 帧对敌伤害字和 7 连击，终场回镇 4 级 40 金。预演共 2,819 帧，事件轨原声合成 46.983 秒，43 个音效事件，两次 RoomClear 与画面同步，PCM 峰值 −10.1 dBFS。

## 正式命令

`python -B -X utf8 .agents/plans/p4/solo/PolishFlow/flow.py .agents/tmp/polish-build/run-polish03 <本版raw.sha256文件摘要> --look`，再用 `python -B -X utf8 .agents/plans/p4/solo/PolishMovie/movie.py .agents/tmp/polish-flow/take-... --publish <同摘要>`。全片按本次自然抽取结果，连续画面不剪接；使用本次随帧记录的游戏音效和原包音源按事件回混，非桌面录音。`report.json` 记录实际帧数、开包款式和启用帧号；`frames.tsv` 每行与 Unity 帧号对应，`digit` 是在用数字、`digit_choice` 是预览项。采集结束后复核源包、隔离副本及存档，编码后全片解码验证。
