# 三版城镇 · Windows 实包采集

`D:/dnf`、`master`。旧版南门 PNG SHA-256 `ea2804c9fdbb0f53564666dda73cfe5e1ef36cc0b5c8b0a87bd7d7dbe8e3868a`。

初版 `run-town01` 已同包实拍，清单摘要 `7ea1b442ff9a0834c46b711068aa3b5fd61451a741388673684005d511b50d0d`。原件逐件校验，隔离副本只改 `app.info` 和 `globalgamemanagers` 等长产品名。`p4-towncapture/town-41vqu8ev` 55 张图、原生产 D3D11 Player 正常退出、证据清单 SHA-256 `31f27a456d8c18d2ef9d508d4d500055ab96aa31bb0866fef6fdaab52186302e`。三案南门、切主题、切夜景、15 项菜单打开/返回、点击跑步、Esc／Z 与方向键有效。夜市写入独立 `town-style-v1.txt`，日志只有无音频与离屏 D3D11 的既有提示。向上移动的初轮全屏差值误报已离线复核：角色白发顶部 y=355 → 336 → 327。A 版开场青棠的末尾“下。”独占一行；已通知对口组。未导出初版。

2026-12-28 上海，二轮 `run-town02` 清单摘要 `7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742`，实拍目录 `.agents/tmp/p4-towncapture/town-6nhmljpq/`。生产 D3D11 Player 正常退出，62 帧 PNG 加输入、日志、记录、报告共 66 项，`evidence.sha256` 摘要 `de56ec3d3bdefbd59303bdb6cfb1d509b078a3f65deee0aeabe3b6753db2868e`。同机位三版各拍白天和灯火夜市，至多等待 0.35 秒避开主角眨眼，保留完整 1280×720 原帧。三案切换、夜市写入隔离档、地图/任务/冒险册/设置/南门各 3 次打开和 Esc 返回、跑步按钮、Z 键、左移与上移均通过；上移发顶 y=355 → 337 → 327。

已逐张查看四张交付原图及 `review/{choice,hover,buttons,return,walk}.png`。A 的六枚图标均能在悬停时显示提示，移开后收起；开场青棠按句两行显示。三案街头指引已不重复显示 Z，地图仍保留按键说明。C 离站后右下仍显示操作说明，属后续视觉取舍。A/B 取样在限时青棠提示消失前，C 取样在其消失后。未见阻断问题。使用窗口消息，未验真人操作；设备无声，未验音频。

本轮导出至 `Builds/暮铃镇-城镇界面三案-20261228-000215/`。四件原图已逐件确认与原帧 SHA-256 相同：

| 文件 | 原帧 | SHA-256 |
|---|---|---|
| A-铜铃青釉.png | day-A | `faa7f1b4cae1c80597d12d3d5736c8d3deac19160b4f81d0ea08c8f44b4af2ac` |
| B-纸墨游记.png | day-B | `d1ccf35c3e3dafe9d305d115aa8ada9a3373d1cb66f157a2c8bad910cf230aeb` |
| C-绯红战徽.png | day-C | `11c4ebe1204aedb78690fb4dceb58c4d821b14d2afb2496ce3bc428688379f8a` |
| 城镇风格-界面切换入口.png | day-A-style | `aaf44b12fa7b6afbba92d5315106a1f6eed090e1f603abb54a54d66e82675368` |

另交 `三案昼夜对照.png`，三行依次为 A、B、C，左白天、右夜市。六张已锁定的实机原帧等比缩放至 960×540，无裁切；合图 1996×1840，读回像素及目检通过。SHA-256 `e29d1c43bb4ebb0f1d2aaca0b49d26b48a095fe24178cc0930bd11c243bac068`。`compare.py` 可复建，重跑时核对已有文件。

```powershell
python -B -X utf8 .agents/plans/p4/solo/TownCapture/capture.py .agents/tmp/p4-townbuild/run-town02 7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742
python -B -X utf8 .agents/plans/p4/solo/TownCapture/review.py .agents/tmp/p4-towncapture/<town-测试目录>
python -B -X utf8 .agents/plans/p4/solo/TownCapture/compare.py
```

只复用 WalkQA 与 WinSword/QA 已有的私有身份、按 PID 确认子窗、离屏 D3D11、窗口消息和 `PrintWindow`。用正式 DLL 与图集，不启动 Unity 编辑器。白天和灯火夜市各先截三案，再测试点击与键盘。实机原图和日志在 `.agents/tmp/p4-towncapture/`；目测合格后，`review.py` 加 `--export-reviewed <evidence.sha256摘要>` 仅复制三张白天原图及切换入口图到新建 `Builds/暮铃镇-城镇界面三案-时间/`。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组仅记独占范围内的进度，交接由龙汇总。
