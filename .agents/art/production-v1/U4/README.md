# U4.1 · 铃庭环街 / 暮铃镇 HUD

2026-12-25，离线候选，待主会话审图。先看[南门原尺寸](preview/gate52.png)、[六设施](checks/facilities.png)、[修复互斥](checks/routes.png)、[两路灯光](checks/lamps.png)、[检查表](CHECKLIST.md)。全部预览是独立排版，不代表正式客户端已运行。

| 文件 | 用法 |
|---|---|
| [source/copper.py](source/copper.py)、[png](png/) | U4 原创像素格：门楼 24²、铜钩 10×22、绳结 17×9，透明 RGBA；顶栏 1×34 和底栏 1×23 是不透明横向重复纹。以 2 倍最近邻显示。 |
| [source/build.py](source/build.py)、[layers](layers/) | U1.1 九宫绘制与 U4 状态排版源；21 张 1280×720 无字透明层，分别供固定栏、提示、弹窗、战斗交接参考。弹窗不含暗幕，镇内另蒙 (15,21,47,142)，范围 `[0,68,1280,606]`。多态复用同底。 |
| [preview](preview/) | 58 张原尺寸试排。带汉字、键名和数值的页面仅供看效果；地图、角色、动态文字分开合成。仓库/工坊按 U3 成图直接覆盖。 |
| [source/check.py](source/check.py)、[checks](checks/) | 对照与窗口图、[逐屏文字/按钮/图标框](checks/layout.json)、[输入指纹与结果](checks/report.json)。坐标为设计单位，左上角 xywh。U3 内层控件见原包。 |

工程根用已有 Python 3.13.2、Pillow 13.0.0 和系统微软雅黑，执行 `python -B .agents/art/production-v1/U4/source/check.py`。脚本只写 U4。先检查上游版本，复验会重新导出本包图与 JSON。

任务提示见 `docs/美术并行排期与提示词-v1.md` U4；只读 `Config/World*.csv` 三表、Item、CharacterProgression、DungeonRoom，以及 `Assets/Scripts` 中 M3TownHud、M3TownGame、WorldService、AdventureSession、InputKey 等。约 13:41–14:14（上海时间，含核对、制稿和复验），未付费、未安装、未调用外部生图服务，未写正式工程、未提交。

图稿取自本工程及本轮原创。U1.1 铜扣、边框、锁、选中箭头与字形检测从 [U1](../U1/README.md) 只读引用，I2/png 三路线、经验、HP、MP 按 16² → 32²，U3/preview 原尺寸两页间接含 I1。沿用各包来源与用途限制；字体只在当前机器调用，不分发字体或字库。`production-a` 以下均位于 `../../maps/dusk-town-rework-v1/production-a/`。借用的主角为 `Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png`；战斗页借 `Assets/Art/World/DuskTown/battle_{tower,mountain}.png` 作为衬底。此包只作内部候选审图。
