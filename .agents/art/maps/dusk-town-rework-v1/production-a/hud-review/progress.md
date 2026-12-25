# 铃庭环街 A · HUD 归档（2026-12-25）

[29 组原图对照](index.html) · [南门四位置](gate.png) · [逐项测量](results.json) · [离线复验程序](review.py)。在工程根运行 `python -B -X utf8 .agents/art/maps/dusk-town-rework-v1/production-a/hud-review/review.py`，需要 Pillow 和本机微软雅黑；复用已归档的 captures 即可复测，不依赖 `.work/` 或启动播放器。

续核完成，可送审。复用原隔离 Mono 播放器 `1798187291732337700`（Unity 2022.3.62f3 / D3D11）的 [报告](../hud-visible/captures/report.json)、[640×360](../hud-visible/captures/640x360/) 和 [1280×720](../hud-visible/captures/1280x720/) 各 29 张帧末截图、`pass.txt` 和 `text.tsv`。来源是缓存播放器 + 重新编译的运行时代码；没有重新启动 Unity。旧 `.agents/tmp/town-hud-visible/` 的早期单图尝试不计入结果。

| 世界坐标 | 提示位置 | 640 档框顶 / 净距 | 1280 档框顶 / 净距 |
|---|---|---:|---:|
| (318,53) | 脚下 | 308 / 5 px | 616 / 9 px |
| (318,52) | 头顶 | 222 / 10 px | 444 / 20 px |
| (320,36) | 头顶 | 222 / 26 px | 444 / 52 px |
| (318,34) | 离开范围 | 隐藏 | 隐藏 |

净距取原截图门道中部相对 `no-clue.png` 空门道的像素差边界到提示框边缘。角色在这四个采样点未被提示或底栏挡住。探针用 `walk.Place` 置位，不能证明真人来回跨线无跳动。

两档各 100 项记录通过，596 / 625 条 HUD 文本记录分别涉及 305 / 309 个不同汉字。探针没有报缺字、超屏或尺寸溢出；自动换行只测高度。改键后 `右Shift` 同时出现于键帽和底栏。按键面板自身字体不在探针范围，640 档小字偏细，另看 [小屏原图](../hud-visible/captures/640x360/keys.png)。

检查到文字框相交，但没有看到字形重叠。1280 档经验左起 510、实测宽 82，首项材料最早从 638 开始，至少空 46 px。工坊名称左对齐、未解锁原因右对齐，按实测字宽至少空 42 / 122 px。旅店恢复状态同为右对齐，路线标题与说明各自垂直居中。以上限于已拍状态，未覆盖高等级长数值、所有改键组合或其它宽高比。

**排版建议，未改候选。** 640 档 [道场](../hud-visible/captures/640x360/dojo.png) 的「次。」贴近首个按钮，可把 `DrawDojo` 说明改成「手动战斗，可重练本房。四槽装备与强化生效，首通只奖励一次。」；[裂墙](../hud-visible/captures/640x360/clue.png) 的「后。」单独成行，窄屏可在分号后主动换行。1280 档 [工坊](../hud-visible/captures/1280x720/workshop.png) 的「级。」单独成行，建议将成功率单列一行，下行为「失败只耗材料，不碎装、不掉级。」。这些改法尚未实拍。

本机已执行 `python -B -X utf8 .agents/art/maps/dusk-town-rework-v1/production-a/hud-visible/verify.py 1798187291732337700`（依赖原包 `.work/`）。[验证程序](../hud-visible/verify.py) · [采集探针](../hud-visible/VisibleTrial.cs.in) · [候选补丁](../hud-visible/captures/M3-U4.patch)。测试注入按键及窗口点击、模拟结算，声音设备未初始化；不含真人操作、音效或正式工程验收。

token 用量或压缩阈值不可读取，无法精确判断 90%。
