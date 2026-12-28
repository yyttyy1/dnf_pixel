# 战斗三案实录 · 采集准备

2026-12-28 上海，`D:/dnf`。仅准备了采集和出片脚本，已检查 Python 入口、QA 编译器及窗口工具适配、暂停与三案坐标、角色图层和首领预警读取位置。尚未运行新版 Player、编译采集 DLL 或发布影片。等龙放行并提供 `run-battleNN` 和 `raw.sha256` 文件摘要。

1. `python -B -X utf8 .agents/plans/p4/solo/BattleFilm/capture.py .agents/tmp/p4-battlebuild/run-battle01 <raw.sha256 文件摘要>`。只在新 `p4-battlefilm/take-*` 下复制包体、替换 QA 身份和采集 DLL，并复制 `profile-readc4` 合成档。Win64 D3D11 1280×720，输入适配器自动按键，隐藏子窗鼠标消息点击暂停及 A/B/C，逐帧保存 RGB、角色动作、战斗时钟、连击、首领预警与音轨状态。
2. `python -B -X utf8 .agents/plans/p4/solo/BattleFilm/render.py <take 路径>` 检查全程、提取无损全景与关键帧。查看 `contact.jpg` 和 `stills/`，可用 `--shots A帧 B帧 C帧` 指定同一局原始帧下标。
3. 上一条追加 `--publish` 出片；沿用 `p4-fightmix/mix.py` 的原声渲染方法，严格使用本局 `audio.tsv` 及新版构建输入中的 WAV，不录声卡。取最后连续 1200 帧，每案至少 360 帧。解码核对双轨 20 秒、采样数、峰值与换案前后画面，再发布到 `Builds/暮铃镇-战斗三案实录-时间戳/`，检查 `decoded.jpg`，回报龙和打包组 `take` 路径及证据摘要。

token 用量或压缩阈值不可读取，无法精确判断 90%。项目交接由龙汇总。
