# 2026-12-25 · 铃庭环街 A / Unity 隔离试接入

**隔离验收通过。** 本机 Unity 2022.3.62f3、Direct3D 11；原项目、用户档和键位、组装目录未改，未提交。候选仍待主会话统一接入。临时工程和原始日志仅在 `.agents/tmp/town-unity-trial/`。同级 `hud-trial/M3TownHud.patch` 是唯一使用的 HUD 修复。

实际 DuskTown Play Mode 相机画面：[默认](editor/town-1280.png) · [断口](editor/broken-bridge-640.png) · [桥上](editor/open-bridge-640.png) · [修桥](editor/bridge-1280.png) · [修钟](editor/clock-1280.png) · [普通通关](editor/ordinary-1280.png) · [救援](editor/hidden-1280.png) · [再开旅馆](editor/inn-1280.png)。这些是 `Camera.Render` 直出地图和角色，**不含 IMGUI**。后台隐藏窗口的 `ScreenCapture` 回读全黑，未纳入交付；提示框记录见下文。

## 证据与边界

- [来源指纹](fingerprint.json)：组装清单 SHA-256 `2516b7cbf7b7e6dc4331a261e3dfbbaa1bfab2e7c52f58be0186007c95c37f87`。逐文件检查 8 个 PNG、解码 RGBA、源 `.meta`、原场景 GUID 和导入后副本 `.meta`。原场景字节一致，无重绑。只取实际脚本、场景、配置、角色与依赖图、两个 Editor 入口和项目设置，用 Unity 自带 11 个包，未复制根项目缓存或插件。
- [实测导入](imports.tsv)：8/8 Sprite Single、640×360、中心 (320,180)、32 PPU、Point、Clamp、无 Mip、NPOT None、sRGB、FromInput、透明色扩边、无压缩、Standalone 无覆盖。全不透明底图导入 RGB24，七层 RGBA32。运行中逐层查精灵、排序、位置、缩放与开关。
- [校验及测试](rules.json)：`export-config --check`、M3、Input、Combat、Progression 均通过。[日志标记和哈希](evidence.json)：先用原 HUD 跑项目自带 M3PlayModeSmoke，180 帧 `M3_PLAY_MODE_PASS`。合入 HUD 补丁的副本再跑探针，`TOWN_TRIAL_PLAY_PASS frame=180`；`BuildDuskTown.Windows` 成功，独立版 [M3 冒烟](smoke.txt) 实际首房通关→获取绳→修桥→保存→重开通过。三次编辑器启动在脚本执行前均记录两条原生 `SUCCEEDED(hr)` 断言，场景检查期间未触发脚本异常或失败；后台音频与真实手感未验。
- [实走数据](walk.tsv)：场景中的 `TownWalkController.Tick` 每次走 1 像素，共 5,272 步，按站点让 `M3TownGame.Update` 计算 `Nearby`、提示和脚点；非人工按键。两态各九点可交互，钟楼 (586,196)，断桥停在 (124,112)，修后走到 (28,112) 再回 (108,112)；选钟仍挡桥。南门外从 (320,86) 横穿会撞门柱，验证改走主街绕行，未改碰撞。`mask` 从左至右依次底图、修桥、停钟、响钟、门灯、全街灯、旅店、救援。
- 两支都实际 `OpenRoute` 进同一第 3 房双阶段守门人，桥路不可敲铃，钟路等预警后敲铃一次、二次拒绝。用 `GrantRoomClear` 准备材料，真实 `ConfirmRepair`、反选拒绝，`CompleteRoute` 或 `DiscoverHiddenEvent` 直接结算再回城，普通仅门灯、救援门灯加全灯及归灯、救后裂墙提示消失，`RestAtInn` 开店。5 次独立重新读档核对状态。此处不表示真人完成首领及撞墙事件。
- 两套实际场景运行（Play Mode 相机 16 帧、独立版相机 24 帧），每态均查 640×360 和 1280×720。对照八图按项目 `m_ActiveColorSpace: 1` 在**线性空间混合**后转回 sRGB，去掉角色 58×57 逻辑像素包围框，40 帧最大通道误差 **1/255**。岸石 (68,236) 每帧 RGB **111,114,86**。普通 sRGB 字节直接混合会把灯影算暗；如桥影 (70,261) 实测 (109,118,79)，普通 PNG 合成为 (82,98,77)。保留 16 张编辑器图和 8 张独立版门口图；另 16 张独立版同视角图保留本地指纹。
- [HUD 调用参数](hud.tsv)：后台不产生正常屏幕重绘，另在独立版副本给 `Box/Label` 添加记录器，使用运行中的 `M3TownHud.DrawTownChrome` 主动执行一次，记录期间跳过实际按钮与 GUI 绘制；补丁条件、文字及坐标完整保留。两分辨率 29 个站位的逻辑坐标与内容完全一致。游戏坐标 [318,53](player/gate53-640.png) 框 y=616，[318,52](player/gate52-640.png) 与 [320,36](player/gate36-640.png) 提到 y=444，[318,34](player/gate34-640.png) 距离 40 不显示；对应文字 y=624/452。链接为同站位相机图。实际字体、屏幕叠加、切换手感及不同宽高比仍需可见窗口人工复查。

## 复验

在项目根目录执行，使用已有 `D:/Unity/2022.3.62f3/Editor/Unity.exe`、Python + Pillow、pwsh 和 Node。脚本只在指定临时目录生成副本，进程各用独立 `-save-path` 与 `-input-settings-path`。同一临时工程不要并发打开。`verify` 使用 HUD 补丁、Windows 构建和双分辨率探针；最后一步读取最新完成批次并刷新本目录证据。

```powershell
$trialDir = '.agents/art/maps/dusk-town-rework-v1/production-a/unity-trial'
python -B "$trialDir/run.py" rules
python -B "$trialDir/run.py" smoke
python -B "$trialDir/run.py" verify
python -B "$trialDir/evidence.py"
```

token 用量或压缩阈值不可读取，无法精确判断 90%；本阶段按派工边界仅记录在独占目录，统一交接由主会话负责。
