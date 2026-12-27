# Win15Ready · 双职业单机入口预检

2026-12-27 上海，`D:/dnf`，`master`。仅为龙准备开发副本。未启动编辑器或 Player，未生成 Windows 包，不是 Mirror、Extend15 或版本发布验收。

- 父本 `.agents/tmp/p4-game-join15/merge-4c1n2mzv/Mirror/Project`，清单 `b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834`。副本 `.agents/tmp/p4-win15ready/ready-zq3n9kue/Project`，清单 `82fb140e2970d37736ed34b76eb946c12f252a9041e92b01b6a0022b2fa8230a`。只替换 25 件；`before` 保存原件，在 `rollback/Project` 实退 2,063 件与父本逐一相符。
- 产品 `DuskBell / TwinJourney15`，独立 productGUID 与 `com.duskbell.twinjourney15`。预计玩家根 `%USERPROFILE%\AppData\LocalLow\DuskBell\TwinJourney15`，角色、设置、镇景在 `CampaignProfile`，三类 Mod 在同级 `local-appearance/Mods/{Skins,Residents,Towns}`。不扫描安装目录的旧档，不显示旧档继承；不共用 `SwordJourney` 或默认 `DnfPixel` 外观目录。
- 首次进入剑士；F2 或冒险册 → 角色名册 → 新建角色 → 召唤师；重开保持出战者。保留十页、五景、三桩阵、支线挑战、雾渡、灯会、回响与单人终局，交易仅本地报价预览。双影演武、分段练习、旧测试页、F3 大厅、远征及联机寄售无入口，禁联网与演武结算。未启护石、开发 GM、P109 手令或轻耗。保留共享模型、未开放页面实现与资源，不能据此宣称剔除了所有联机代码或资源。

**离线预检通过**。有效记录 `ready-zq3n9kue/qa-wya5xqqm/`，[报告](report.json) SHA256 `09c4746b0739ff1101d0354afd18bb2b07e064e49bbc50154d8c0808d49170ba`，另附[清单](candidate.sha256)、[差分](delta.sha256)、[逐行改动](changes.patch)、[离线依赖](offline-manifest.json)。

- 4 个程序集 1 + 375 + 49 + 10 共 435 源，0 错，4 个原有 CS0169。托管画布与替代键盘复用 HubJoin 的菜单、战后和镇景脚本，双职各 248 项，含 17 页签、F2、F3 及替补键关闭、单机报价、五景预览与重开。名册绘制是替身；[合成档](Solo.cs) 单独实测默认剑士、创建召唤、重开切换、改键、双方夜航与灯会结算去重、拒绝双影和网络、旧档哨兵不变。终局、活动整场及实际画面仍需另验。
- 1,053 个唯一 GUID，Campaign 场景引用、十页编译方法、5 份不同 1536×864 镇景、199 张 Resources PNG 与 56 份二进制 PNG、7 套图集 27 页 24,321 个图块 3,973 个非空动作帧及 7 套衣装压缩层已核。116 个 WAV 核 48 kHz、声道、帧数与内容长度，构建入口 `P31ValidateAudio` 扩至全部 116 条，含未开放演武资源。5 个本地包核版本及 6,443 件清单，14 个内置依赖按锁表闭合，未运行 Unity 包管理器。

用 Python 3.12+ 在工程根执行 `python -B -X utf8 .agents/plans/p4/solo/Win15Ready/ready.py` 新建副本并验证。附 `--source <含 Project 和 candidate.sha256 的私有层目录> --pin <清单 SHA256>` 可复接新版，挂点漂移时停下复核，不能直接移植旧清单结论。`--check <ready-目录> --pin <副本清单 SHA256>` 新建验证目录；`--undo <ready-目录> --pin <副本清单 SHA256> --parent <父清单 SHA256>` 从原件重建另一目录，不改现有副本或存档。需保留 `game/HubJoin`、`game/V13`、`ui/Hub`、`prep/P31`、`prep/P15`、J16 编译引用、J07 包缓存、.NET 8 和本机 2022.3.62f3 托管库。

实际出包前：

1. 等龙确认 Mirror 验收与 Extend15 两项合流后的冻结输入和开关，按新指纹重跑。旧 WinSword 构建器锁定单职业、47 条音频和 174 张贴图，不可直接用作双职入口或放行门。
2. 另建短路径构建目录，只复制已核 `Project`；按验证目录 `cache.sha256` 从 J07 缓存复制到与 `Project` 同级的 `pkgs`，核对文件，再用 `offline-manifest.json` 替换新构建目录的 `Project/Packages/manifest.json`。重新冻结输入；确认有效 Unity 许可、2022.3.62f3 Win64 Mono 模块和足够导入时间。仅待允许后对新目录走 `BuildCampaign.Build`，唯一场景 `Assets/Scenes/Campaign.unity`，`StandaloneWindows64`、`BuildOptions.None`。以该版音频导入数、注册依赖、成功结束日志与产物清单为准。
3. 同版 Player 需另验 DLL、资源尺寸及五景原始字节、独立测试身份下的 D3D11 画面、双职新建和重开、旧档零串写、单人活动和终局、正常退出、无开发残留及压缩包解压校验；用双职说明，保留旧版独立目录。不能把本页托管验证当作 Unity 导入、实际通关、真人体验或发布许可。

本页兼本支交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
