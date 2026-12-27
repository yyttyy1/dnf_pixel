# WinSword · 隔离 Windows Player 自动输入验收

2026-12-27 上海，`D:/dnf`。只在 `.agents/tmp/p4-sword-qa/` 新建独立测试副本；不把驱动、测试档或临时产品名放入交付。`replay.py` 默认只编译，需指定同版工程、供读包目录和 `--play` 才运行 Player。未启动 Unity Editor。

## 13:44 起 · 十页五景候选 `run-uzww46nv`

同版 `--play journey --gui` 在 `.agents/tmp/p4-sword-qa/journey-69ivvbe8/`。137 项原包逐件相符，`raw.sha256` 哈希 `9bfc6268d587e42411b7918209ee40a01fa0b6ad3c03fbcd152c70d517e80615`；生产 `DnfPixel.Campaign.dll` 哈希 `38bf161c7aad7232514eb6f1d2b5554852b36396b1e4acc63cb6dd7403c15b0e`。`inputs.json` 记同版 Windows `.rsp`、249 源指纹、测试 DLL 和独立身份。仅副本替换测试 DLL 和等长 Unity 名称；有实际 D3D11、IMGUI 重绘，输入在适配器和表单中自动注入，不等于真人点击、原 DLL 操作或音频体验。

```powershell
python -B -X utf8 .agents/plans/p4/solo/WinSword/QA/replay.py .agents/tmp/p4-win-sword/run-uzww46nv/Project --package .agents/tmp/p4-win-sword/run-uzww46nv/Project/Builds/Campaign --play journey --gui
```

- `fresh.log`：新建剑士后按 P/I/T/B/V/O/L/J 依次打开并退回，街上触发任务引路，首战后打开结算。角色、道具、交易、商店、分解、拍卖、邮箱、任务、引路、战后全部有实际重绘。新档空邮箱、无钱的拍卖限制、使用中装备不可分解均有显示。单人报价页仅核显示；未实测成交、邮件领取、多人或真人。
- `overview.jpg` 总览及 15 张 1280×720 原图在上述私区；`screens.sha256` 清单摘要 `2902ae72ae3002a9c0d188eefb0bfd4dcc25312c767666757c5086d801500f88`。五景按 1 春庭 → 2 雾港 → 3 雪松 → 4 夜市 → 0 原貌 → 4 夜市应用，每次 `town-style-v1.txt`、场景索引与预期相符。中心 960×540 地图画面对比原貌有显著变化。另预览原貌后 Esc 取消，仍为夜市，角色存档未改。`reopen.log` 重启恢复夜市，角色 Lv2、30 金币，6 文件不变。
- `journey` 完整执行退出码 0，14 次 D3D11 进程、7 次保存退出、7 次独立读回（每次 6 文件字节相同）。同一新剑士四章 16 场胜利，结章 Lv10/20/35/50，金币 120/300/540/840。第二章提升井战败 1 次，R 重试 HP 回到 335 并打通。第三、四章沿用驱动 `Time.captureFramerate=30`，非真实性能计时。
- `finale.log` 起拍、错拍、倒流、折线、返照、留痕各确认 `silencer` 贴图；第 2146 帧 bossHp=0，2149 帧 SouthGate 已存首胜。`profile-readfinal` 与 `profile-finale` 的角色 payload 只追加一次 `ending:ENDGAME_TRIAL`；`ended.log` 重启仍为已通关、50 级、16 场、840 金币。
- 原包前后 137 项汇总指纹均 `3fdf76cc3c0429b6ccf62b69395ff01b6ded52e337b8b86975433a28db3272e0`。私区 `evidence.sha256` 合计 120 项（驱动输入、日志、截图和合成档快照），清单摘要 `f68f1bd67ef1521a6e5134cfed20c962baa9ae199ef8726dc7de2d7c36df6829`。测试材料不进成品。回退只需停用 QA 副本，原件无修改。

## 12:44 基础包结论

`run-qzimnut0`（J34 + Entry，未含十页五镇）校验 `raw.sha256` 的 137 项，清单 SHA-256 `22db41a533d5c3adea45919d0ab67811cd15bbee0e1cae053cc8dc70f398df98`；原包复算 `b23658a5f5498bdc2a4d71828fc0adcbf93ef7722313f4cf1ca56b4901ab9134` 前后一致。

- 前两次 `first-1iqa3vmo`、`first-yojbmk7o` 及 `textures-qehfnr6x/graphics.log` 的 `gui=0` 均不是图形界面验收。`first-gmtxww7r/fresh.log` 复现：子窗隐藏时无 IMGUI 或帧同步，约 7,000 帧只过 1.21 秒、白石路 X 192→213.875，早于到达即撞 7,500 帧超时；暂停为 false，角色仍在移动。属于驱动时限误判，未改玩法。
- `graphics.py` 只对私有进程 PID、私有透明离屏宿主的 Unity 子窗恢复绘制；宿主零透明、不激活、穿透，不使用真实键鼠。`first-cjf1b6mb/` 同包 `--play first --gui` 复测通过：新建剑士／下一步／确认创建三次实际 IMGUI 按钮分支，输入为测试注入。X 从 192 走到 416.875、战斗 `watcher_guard`，首胜升 Lv2，F5 后经暂停菜单确认退出；`reopen.log` 第 5 帧 gui=8，存档 5 文件逐字节不变。`journey-x5hriyb7/ended.log` 另有基础包无图形 16 战 Lv50 终局读回。
- `compile-oj_8f0g4` 用旧引用预编译十页五镇 249 源，仅作准备。新版 `Pages.cs`、`pages.py` 在实际重绘时从私有 Player 帧缓冲取画面，并对任务、风格预览与切换、取消、磁盘偏好和重启作断言；等待同版构建清单。

预编译：P74 `joined/prepared/Project` 加 WinSword `Entry.patch` 的 10 个变更文件，在 `entry-hdcx4bsp` 以旧 J30/Fix 的 Windows 编译引用和实际 219 份 P74 源预编译通过。源有 174 张 `Assets/Resources/P4` PNG。此步骤不算实包通过，待构建负责人交包后将用同版 `.rsp` 和同版资产重编驱动。

```powershell
python -B -X utf8 .agents/plans/p4/solo/WinSword/QA/replay.py <Project> --package <Win64目录> --play textures
```

- `textures`：逐项按源 PNG 宽高比对 `Resources.Load<Texture2D>`、Point/Clamp、无 Mip，并用 `WornBook` 合成剑士站姿、普通攻击、城镇与战斗动作。仅加载，不代表真人观感。
- `first`：暂停/恢复、F2 新建剑士、首战、F5、菜单确认退出、重开。`journey` 继续至普通线四章 16 场、终局六段、回镇与重开；可用 `--resume` 接同源同包同响应文件的新建快照。
- `summit`：只读复制旧合成档 `trial-fag6sw_d/profile-readfinal` 至测试安装目录，走 P74 迁入，核实旧档及备份，再打六段、回镇、重开。比较通关前后只追加一次 `ending:ENDGAME_TRIAL`。

驱动复用 `solo/Player/close/SoloDriver.cs`，由临时 DLL 在 `LateUpdate` 给按键适配器提供输入。无图形模式若不触发 IMGUI，姓名、名册新建使用表单回调；`--gui` 只接受真实重绘，向名册和城镇风格的按钮注入确认结果。重定向用户档根与 LocalApplicationData 兜底；Unity 原生产品名改为等字节长的测试名称。战斗时另读实际 SpriteRenderer，核实身体、武器、敌人、终局首领有贴图。均为隔离自动输入、无音频、非真人、非原 DLL；图形与无图形证据分列。

token 用量或压缩阈值不可读取，无法精确判断 90%。
