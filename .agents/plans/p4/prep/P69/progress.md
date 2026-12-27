# P69 · 双影馆提示音 · 2026-12-26 上海

[离线试听](index.html) · [音库与指纹](bank.csv) · [实测触发序列](plays.csv) · [生成源](forge.py) · [C# 绑定](Runtime/MirrorSounds.cs) · [接入脚本](wire.py)

V15-Join 预制件，15 个原创非音乐拟音，48 kHz / 单声道 / PCM16。固定种子滤波摩擦、非谐振模态和随机散落；无录音、乐段或外部样本。摹影如蘸墨，锁向是快门，拨镜有棘轮落挡。第 300 拍 `Ray + Reflect + Break` 只触发一条含折返和碎响的 `MirrorRebound`；破屏分练只播短碎响。回看五键共用纸套与卷轴质感。战场和面板分别最多两条，同类同音未结束不叠开；本包全部同时满量的绝对峰值上界 0.86，不涵盖其他音源。静音继续用 P48 的留印方向、角位、光路、拍数及 P50 文字；不改输入、时钟或战斗规则。

**实测**：在 `D:/dnf` 跑 `python -B .agents/plans/p4/prep/P69/check.py`，自动在 `.agents/tmp/p4-prep-p69/` 新建隔离区。基线 J26 `e5583e76…7f00e`，逐件见 [inputs.sha256](inputs.sha256)，[evidence.sha256](evidence.sha256) 摘要 `9d444615cca3ed9953283d98acb246e4bfad7b58a2ad7e46e25a2ae03b1bd51b`。P23/P39/P48 规则和 MirrorVisit、P50、P56、P57 接口，201 份工程 C# 9 源 + 检查器合编通过，仅 M4Game 三个既有未用字段警告。音库逐字节重建、端点、DC、RMS、指纹、重复安装拒绝通过。

两次 6,009 项断言通过，62 条混音器触发记录一致。单人 889 拍、双人 853 拍过关，含入场共 1,744 帧逐帧对照，静音零声；模拟每六拍收快照、丢第 66 拍，双人第 61 拍拨镜在 72 拍仅补一次，超过 12 拍拒绝。失焦、无设备、静音恢复、重练旧帧、练习、保留其他菜单声通过。P50 实际记录 325 拍，连续 279 次拖动只占一条移拍声，回看跨越破屏不重触场内声。试听页 Node 模拟控件及 15 路径通过；未做设备实听。

**V15-Join**：仅在 `.agents/tmp/p4-v15-join/` 新副本已装 P48/P50 后执行 `python -B .agents/plans/p4/prep/P69/wire.py <副本目录>`。写 36 件：音频及导入元数据、监听器、SoundBank、CampaignMixer、CampaignSounds、MirrorVisit。单人签入、逐拍、重练、退出自动接，走 `game.Sound → CampaignSounds.Queue` 和设置页。保留 OnMirrorTick 给 P50。

- 双人每个 `Quay.RunId` 持有一个 `M4Game.MirrorPairPanel`，每次接收有效 P49 视图调 `pairPanel.Listen(view.Frame, view.Recent)`；断线同局保留实例去重，换局或离开调 `Dispose()`。不从 Draw 或旧录像传帧。
- 战后在 `panel.Open()` 前，单人调 `hud.BindMirrorReview(panel)`，双人调 `pairPanel.BindReview(panel)`。换席改绑新面板，关闭后传 `null` 解订阅。原 `ReviewCue` 驱动，不追听游标。

待 V15-Join 在同版副本接上述双人和回看入口、P49 实链及 P57 全库，核 Unity 导入、实音和实体双机。回退用接入前副本，整版失败退 V14。仅写本包和个人临时区，`master@0ae590c` 未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
