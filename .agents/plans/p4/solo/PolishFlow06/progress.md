# 暮铃镇 · 第六版连续流程

`record.py` 用 Win64 D3D11 的私有副本，独立程序身份、临时角色和个人设置。驱动实际场景的输入接口，不修改奖励、随机数、角色属性和存档。录制时钟 60 Hz，桌面隐藏子窗口，在 IMGUI 后捕获 1280×720 全帧。保留原工程、原成品和其他会话的记录。仅使用 `.agents/tmp/polish-flow06/` 下新建的 `preview-*`、`take-*` 和 `encode-*`。

- 从出生点 `(720,716)` 打开跑步，直下踩进南门；前往白石线，首战升级并回镇。检查开包前后余额变化、无交互键提示、未自动启用、手动启用成功。二次踩门交任务，走出后再次踩入，进入碎石坡验证新字形，第二次结算、回城和存档核验。出生及两次回城必须均在 `(720,716)`，未自动开页。
- 全程初始账本 0、第一次首通 60、开包后 40、第二次首通后 100；按新单位为 0 → 6,000 → 4,000 → 10,000 金币。检查三次接触帧均以向下键打开南门页，无按 Z 开页。
- `python -B -X utf8 .agents/plans/p4/solo/PolishFlow06/record.py preview .agents/tmp/polish-join06/preview-...` 使用 04 已验证 Win64 副本与 06 联合源码，稀疏截图。`--cache` 可只读重用本组已验证私有副本的大纹理文件。预演无正式视频。
- `python -B -X utf8 .agents/plans/p4/solo/PolishFlow06/record.py record <run-polish06 原始清单摘要>` 仅在 06 版本冻结、正式包 `validated.json`、工程清单和原始包摘要对齐后执行。无损缓存每 120 帧对照 RGB24 哈希，按游戏音效事件对齐原始本地音轨，检查两场胜利音效与结算同帧。H.264/AAC 导出后逐帧解码、抽样验证原图一致性和画面、声音时序，另存关键帧原图。
- 若只需重试编码：`python -B -X utf8 .agents/plans/p4/solo/PolishFlow06/record.py encode .agents/tmp/polish-flow06/take-... <同一摘要>`，不必重录。

04 的既有成片 `.agents/tmp/polish-flow04/encode-_qfxcji1/flow.mp4` 已核对摘要 `ae5fa378158cbd839af557cc1f6da03e42b534680154adc5816f990a26ae15dc`。共 2,819 帧、46.98 秒，抽到街机。用的是 04 冻结源码 + 01 同资源测试程序，按预演留存。

2026-12-28 上海：`preview-ujezfiz4` 的 2,986 帧为旧版 648 出生、开包仍有交互键提示的预演。新驱动已移除旧 `Y<686` 走位，补验出生、空闲、两次回城及开包提示；以 `preview-umbwt31h` 的去提示稿执行 `--compile-only`，272 份 C# 与驱动联编通过，见 `.agents/tmp/polish-flow06/preview-co1n_oyv/`。这一步未启动游戏。按钮新版待 `run-polish06` 同版正式构建与统一录制时段。
