# WinSword · 隔离 Windows Player 自动输入验收

2026-12-27 上海，`D:/dnf`。只在 `.agents/tmp/p4-sword-qa/` 新建独立测试副本；不把驱动、测试档或临时产品名放入交付。`replay.py` 默认只编译，需指定同版工程、供读包目录和 `--play` 才运行 Player。未启动 Unity Editor。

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
