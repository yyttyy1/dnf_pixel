# 剑士画面精修 · 城镇和首战验收

仅在 `.agents/tmp/polish-qa/` 下创建私有测试副本。原包来自 `polish-build/<run>/Project/Builds/Campaign`，运行需给出构建组核准的 `raw.sha256` 摘要。`verify.py` 使用这次 Windows 构建自身的编译响应和源码，验证清单与源文件集合，复用 BattleQA、WinSword 的测试驱动，在副本中重定向身份和存档、注入按键和按钮返回值、按 60 帧节拍读回 D3D11 画面。原包不修改。所有输出为自动输入实拍，非手动试玩。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishQA/verify.py .agents/tmp/polish-build/<run> --play <raw摘要>
python -B -X utf8 .agents/plans/p4/solo/PolishQA/pointer.py .agents/tmp/polish-qa/<trial目录> <raw摘要>
python -B -X utf8 .agents/plans/p4/solo/PolishQA/pointer.py .agents/tmp/polish-qa/<trial目录> <raw摘要> --rewards
```

首战检查项：冒险册开关、南门单路线、进入首战、ABC 界面与悬停、预警和出招、掉血起帧与其后 3/9 帧、连击、奖励结算、返镇、重新读档。对比既有 WinSword 路径的等级、经验、金币、通关计数、奖励与世界状态等字段，重开前后核对全档文件摘要。

驱动中 `world.Frame` 与 `TickReport` 均用 `Time.deltaTime`，战斗设置 `Time.captureFramerate=60`、每帧核对步长并记录 `QA_CLOCK`。这使跳字与战斗按同一节拍推进；旧版首战探针只将 `world.Frame` 切为固定步长，旧跳字位置不能用于精确判断漂移速度差值。`--rewards` 使用已读回的首胜私有档副本，继续通往首章末尾，以核实稠密的双排奖励显示。

鼠标检查另用新身份和独立空档，禁用首战脚本的自动按键与按钮返回值注入，向私有进程的隐藏子窗发鼠标消息，用 `PrintWindow` 读回该窗口。查看冒险册、地标、当前主线、角色、背包、商店、邮箱、返回街上、南门返回与再次确认。

准备阶段：旧只读父本 262 个运行时源文件的探针编译通过，未运行旧包。
