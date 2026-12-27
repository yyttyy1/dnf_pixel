# P67 · 雾渡夜航音效 / V13-Join 预制

2026-12-26 上海，D:/dnf。交 [19 秒试听](Review/mist-demo.wav)：0 秒举钳断缆，2 秒苇灯诱扑，5 秒无信号折浪，10 秒短闪截首浪，14 秒长照露缺口，18 秒首航渡口灯。按实际事件表截取，未混入音乐、其他游戏音效或对白。仅供选听，勿把 Review 放进 Resources。

[forge.py](forge.py) 用确定性噪声、滤波、壳体共振与分层包络从零合成 [21 条单声道 48 kHz PCM16](Bank/)。无外部录音及第三方采样。[索引](bank.json) 含时长、声部优先级、峰值、RMS、SHA-256。单条峰值 −15 至 −10.5 dBFS，首尾归零。沿用 J26 的 `Hurt / RoomClear / Defeat`，不新增音源或存档字段。

## 接入与回退

等 V12 冻结、V13-Map/Crew/Pilot 交齐。在 `.agents/tmp/p4-v13-join/` 内的独立副本完成 P56/P57、P42/P43/P44/P61 后，运行 `python -B -X utf8 .agents/plans/p4/prep/P67/wire.py <副本工程根>`。校验所有锚点、音频摘要、路径和重复安装后，写 47 项：增 `MistAcoustics.cs` 和 21 条 `CampaignSounds/Mist*.wav` 及 meta，改 `SoundBank.Info`、`MistVisit` 和 `MistRooms`。沿用 `Campaign.Sound → AudioCue → CampaignSounds.Queue → CampaignMixer`，保留 `_ => (4,0)` 供 P68/69 接入。回退以接前副本重建，整版依 [links.csv](../../journey/future/links.csv) 退 V12。

- [MistAcoustics](Runtime/MistAcoustics.cs) 每航次一份，按 attempt + 递增 tick 读完本帧全部标志，再进下一步。拒绝旧 attempt、同帧重播。锁索/锁扑提前 800 ms，锁桨 600 ms，二相缺口 1000 ms；按实发事件播浪，不预约攻击。首浪一相单峰、二相双峰；返浪用反吸声。断缆、短闪、转相、暂停、开战和离场清瞬时声；扑空替换触身，受伤只看实扣。死亡/胜利优先。
- 试灯只在步行态首次成立时响，既有灯光和 HUD 原样保留。P57 同席记账成功使 P42 进入 Complete，且进图前没有 FerryLamp 时，才响一次渡口灯。重试写锁、缺图、重画、已获灯再挑战不重发。

## 离线复验

仓库根 `python -B -X utf8 .agents/plans/p4/prep/P67/check.py`，入口会重合成并逐字节核对音源；重新制样加 `forge.py --write`，试听重建用 `python -B .agents/plans/p4/prep/P67/Review/listen.py`。依赖 J26 `e5583e76…7f00e`、P42 已合编输入 `59ba5782…5a57` 的本地副本（本次 `mist-vney6kye`；缺失时由 P42 重建）、P19 编译器入口及本机 .NET 8 / Unity C# 9 引用。所有回放、合成档仅在 `.agents/tmp/p4-prep-p67/listen-kp9z_9q8`。[输入来源](Review/source.sha256) `a1e2a8c2…775e4`，[合编输入](Review/inputs.sha256) `21ec497a…ed408`。

[实际结果](Review/checks.txt) · [逐事件表](Review/timeline.csv)。204 个运行源、208 个含回放源通过，原 M4Game 三个未用字段警告。剑士/召唤师 × 东/西 × 反制并用信号/纯走位各跑有声与音效静音，共 16 次、8 对。每侧 87,724 拍、838 条请求；位置、血量、招式输入、姿态、预警区、提示文本、路线、事件和重读档合并摘要逐对一致。首战停手失败后重开，两战均可无伤过；首次存盘写锁不响，重试成功只响一次。新 21 + 旧 3 条均被混音器接收。本回放所有在播音效按各自峰值绝对值求和最大 0.522（未含背景音乐及其他玩法）。另验 50 ms 多步、暂停恢复、缺图、早按长按、正锁桨短闪、静音、失焦、无设备、旧帧及重复接线拒绝。

实测范围为 P42 合编副本的真实 `MistRooms`、P43/P44 战斗、P57 合成档和 J26 混音器；`MistVisit` 画面接线编译，回放直接模拟队列进入混音器，未启动 Unity/Player。V12 新技能版、实机音频输出、最终画面与真人听感仍待 V13 合流。无正式工程、真实档、共享记录或提交改动。token 用量或压缩阈值不可读取，无法精确判断 90%；本包边界内交接。
