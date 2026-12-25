# 暮铃镇 · 铃庭环街与战场提示版（M4 独立 Win64 试玩）

2026-12-25 上海 **20:15:34**，`D:/dnf`，`master` @ `ffbfc53`。可只读交付 [完整 Player](../../../tmp/m4-play-world-join/Player/)；[Campaign.exe](../../../tmp/m4-play-world-join/Player/Campaign.exe) 需随整个文件夹搬到可写位置。[玩法说明](玩法说明.txt) 和 [127 个文件的 SHA-256](Player.sha256) 已交。用户首次启动时在程序旁新建 `CampaignProfile/`，交付包不含档案、日志或测试脚本。仅写本目录与 `.agents/tmp/m4-play-world-join/`，未动正式工程、前版、上游、原资产、玩家档、规则数值、时钟、选稿、音频或设置内容。未打 ZIP、改入口或提交。

方向键行走。出生在南门，按默认 **Z 看路线、再按 Z 出战**。靠近设施按当前交互键，Esc 返回或暂停；用界面按钮切换跑步、街区图、仓库外观。手记、工坊、技能、装备保留随身入口。地图显示位置与可见站点，救援后隐藏裂墙线索。试炼沿用基础技能，F/G/H 关闭。

## 输入与接线

- [run.py](run.py) `--stage` 仅供全新空目录。校验 [19:42:55 基线](../play-build-next/progress.md) 的 `inputs.json` SHA-256 `a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd`，仅取 `Project/Assets`、`Packages`、`ProjectSettings`。上次 Unity 重写 `ProjectSettings.asset` 的实际字节与新增 25 个 `.meta` 一并锁定，复制 232 项，不复制缓存、Player、日志或档案。审计时基线 232 项未变，副本原有 `.meta`、场景字节相同，14 个外部 GUID 各有唯一目标。
- 首次导入前按 `town-nav → town-hero → town-actions → mine-cues → rift-cues → court-cues → trial-cues` 逐项调用原 `play-*/apply.py` 的 `install(scripts)`，比较每步修改范围。[stage.json](../../../tmp/m4-play-world-join/stage.json) SHA-256 `d2953d5c1102243e152cdb78b2747ffcb7ea62d4692c34ff10b89597db54c36b`。`red_masks()` 两份 1536×864 顶行优先红通道、`layers-v02` 八张运行图和 `resources.json` 对应的 20 张原图集以 `.bytes` 存入 `Resources/TownV02`。`TownCanvas` 按整数镜头裁窗、Point 采样、112×84 镜像与脚点绘制；按当前外观加载五张，切换时释放上一套。地图和步行均读已提交的设施与灯景。
- [join.py](join.py) 仅在已安装、未导入的副本接线。`WorldDriver` 单路调用 `TownInput` 和 `CampaignControls`，菜单、暂停、改键、失焦阻断步行，回镇重置南门。`CampaignHud` 经 `SiteTab/SiteMenu` 处理站点和默认取消确认，快捷面板保留路线焦点。`CombatSliceView` 先 `Draw` 三组再仅以 `ReplacesWarning` 过滤原预警，切出 `Clear`、销毁前 `Dispose`。试炼用 `TrialFightHud`、`TrialFailureMenu`，保留原结算。`BuildCampaign` 保留独占输出路径、环境变量与防重建检查，产品名 `DuskTownWorldJoin`。
- Unity 2022.3.62f3 Roslyn 离线编译通过。三项旧城镇图序列化字段保留引用，有未使用警告。锁定 [inputs.json](../../../tmp/m4-play-world-join/inputs.json) SHA-256 `9ffcec62c63d4760c8cbe1f2bcd139260a51f03655670e16ed7cfb7c0fc4ed9f`。回归全部通过后才允许 `run.py --build`；现有 Player 防覆盖已实测，勿在此处重建。
## 复验与证据

从本目录运行 `python -B -X utf8 tests.py`、`pwsh -NoProfile -File ending.ps1`、`python -B -X utf8 world_tests.py`。下表对应 [私有工作区](../../../tmp/m4-play-world-join/) 的 `<组名>.log`。离线回放使用实际运行规则、配置与独立档；硬件输入、图形设备、按钮和字体由测试替身记录。保留原用例的构造库存、边界摆位等夹具，测试源码均不进入工程。

| 组 | 通过项 |
|---|---|
| campaign、routes | AAA 追斩 16 房、36 结算、Lv90 与试炼结局落档。标准/桥/钟/混合均 1880 XP 进 C2-01，互斥、勘察补打、重试和敲钟。 |
| parry、practice | 9 例格挡反击与改键；Lv58 交付失败锁练习，重试后双扫和精挡实战，重练、暂停、退出档案未变。 |
| rescue、journal | 三路旧塔失败重试、防重奖、救援补偿与满级 +0；63 次手记，三章补做、确认页保护与重读结局。 |
| gear、craft、tabs | 12 槽、20 定义、14 制作、2 升阶、同名目标与跨预设、锁写回滚。真实 `Update/TownHud` 的南门 Q 与 P 改键、Lv58 和 Lv90 翻页、四面板和鼠标返回、救援后六变五，无误写。 |
| town | 双态可达 315821/319778 点，按碰撞数据独立寻路，将直线段送入 `Nav.Move`，18/18 站点走到且可用改绑键进出，镜头一致。另以真实动作位移验停步、暂停、设置拦截，回访出战再回镇。桥钟两档休整、修复失败重试、扣绳一次、门灯、撞墙救援锁写重试只给 80 XP、全灯与隐藏重读，C2 交付失败、C3 两项练习退出。 |
| mine、rift、court | 合并后各章视图与实际位置函数分别回放。矿区 18015 次检查含双盾、后排、断链和保留旧预警；干岸、扣蓝、青闪与破招 2841788 采样零差异；真假镜、封墙每路 159 脚点、弧斩 668656 采样，4109 步 169 事件一致。覆盖暂停、重试、失败、清房和释放。 |
| trial | 真实 HUD 分流，六阶段超时与脉冲击倒，重试清印记、换位、暂停、改键；F/Q/G/H 均未施放。追斩 1953 tick、格挡 2111 tick，锁写结局后重试仅一次。 |

[build.log](../../../tmp/m4-play-world-join/build.log) 有本机授权握手/更新失败提示和 732–733 行两条 `SUCCEEDED(hr)` 断言；2839 行 `M4 player ready`，2848 行批处理正常退出。`python -B -X utf8 smoke.py` 在另一个隐藏窗口副本启动 D3D11，见 [新档](../../../tmp/m4-play-world-join/startup-1798200992486468500/player.log)、[重开](../../../tmp/m4-play-world-join/startup-1798200992486468500/reload.log)、[本轮回放 90 级结局档](../../../tmp/m4-play-world-join/startup-1798200992486468500/ending.log)。三次均出现八层、两掩模、H11、gate，分别 C1-01、C1-01、已通关再战，退出码 0；重读前后 v3 存档与按键字节一致。第一次烟测脚本在前两次成功后缺 Python `Path` 导入，已修脚本并从新副本完整复测。

`python -B -X utf8 audit.py`：127 文件、86,630,124 字节，较上版仅增 `Campaign_Data/resources.assets` 路径。30 项资源原字节全部可在其中找到。SHA-256：

- `Player.sha256`：`e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd`
- `Campaign.exe`：`f5f73d8616a2500e0fb0223d83774e2d7f6a74c1bbdad772f4fefc9bf5812036`
- `Campaign_Data/Managed/Assembly-CSharp.dll`：`71a5e1bae398142e75a6eb54841c0841da61b9561fbd765881f622fde2e2e2a8`
- `Campaign_Data/resources.assets`：`26646f2cc1ec2867201355a2ccf408764c2e21a4ecf75112a71c60f658b0ef85`

仅启动与读档使用真实 Windows 程序。未做人手长程键鼠、实机九站、外观逐套渲染、战斗 HUD 叠层遮挡与可读性、字体性能、平衡、手感或听感验收；本机无音频设备，FMOD 静音回退。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本文件交接，共享记录由协调组维护。
