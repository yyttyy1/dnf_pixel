# P70 · 契灵换阵声音与命中反馈

2026-12-26 上海，D:/dnf，master@0ae590c。交龙供 V12-Join 离线接入。仅写本包及 `.agents/tmp/p4-prep-p70/`，未提交。J26 开发清单 `e5583e76…7f00e`，P38 `7353162b…b83b`；[输入指纹](inputs.sha256)、[接线差分](changes.sha256)、[结果](results.txt)、[复验摘要](evidence.sha256)。

## 声音和显示

[forge.py](forge.py) 用固定种子滤波噪声、短促扫频和衰减敲击生成 21 个单声道 48 kHz PCM16 原创非音乐短音。无外部采样，沿用旧 `Hit.wav.meta` 的导入设置，GUID 独立。[声音表](bank.csv) 含优先级、长度和内容摘要，[电平](levels.csv) 含峰值、均方根与均值。

| 时机 | 单听 | 反馈 |
|---|---|---|
| 折返令 | [发令](Sounds/V12FoxCast.wav) · [去程](Sounds/V12FoxOut.wav) · [回程](Sounds/V12FoxBack.wav) · [去空](Sounds/V12FoxOutAir.wav) · [回空](Sounds/V12FoxBackAir.wav) | 发散风声与回卷风声，挥空去掉撞击。箭头按实际两端算，同令去、回各响一次。 |
| 踏垒令 | [发令](Sounds/V12StoneCast.wav) · [踩中](Sounds/V12StoneStep.wav) · [空地立垒](Sounds/V12StonePlant.wav) · [挡下](Sounds/V12StoneBlock.wav) | 立垒与实际消耗分开。只在拦截成功时报消耗。 |
| 手令结束 | [到期](Sounds/V12Expire.wav) · [中止](Sounds/V12Cancel.wav) | 到时归队不冒充回程，失焦和离场清宠不排队补音。 |
| 桩阵 | [开始](Sounds/V12Open.wav) · [换位](Sounds/V12Swap.wav) · [近桩](Sounds/V12Near.wav) · [远桩](Sounds/V12Far.wav) · [达成](Sounds/V12Clear.wav) · [失败](Sounds/V12Fail.wav) | 近桩较闷，远桩偏脆；转火和换线分别标前移、上路、下路。 |
| 护送 | [来箭](Sounds/V12Volley.wav) · [防住](Sounds/V12Guard.wav) · [受伤](Sounds/V12Hurt.wav) · [灯损](Sounds/V12Lamp.wav) | 来箭用预警席，提前 108 拍即 900 ms；护垒拦截时不再叠普通挡箭。 |

## 接入与回退

在 `.agents/tmp/` 内无签章的独立工程副本上依次应用 P39、P40、P41，再以 `run_path(str(prep/'P70/wire.py'))['apply'](project)` 安装。[wire.py](wire.py) 在写入前校验脚本锚点、文件碰撞、波形规格和摘要。复制 [Runtime](Runtime/) 两个 C# 9 文件及 21 组 WAV/meta，追加 `SoundBank.Info` 的 `V12*` 键，保留 `_ => (4,0)` 供后续包。其余差分为 `Campaign` 战斗属性、每拍作用域、`CampaignSignals` 开局绑定和重复音过滤、`HuntCampaign` 重复命中过滤、`CampaignHud` 文字条。撤回时从 P70 之前的副本重建；无需迁档或还原设置。

`TacticFeedback` 只读 `BattleSimulation.OrderSignal`、`RangeDrill.Signal/Contact`，局/令/程去重，逐敌按目标保留实扣与击倒。桩阵先发出未归属的 `Signal(hit)`，后发带归属的 `Contact`，故普通命中取后者，两令直接用 `OrderSignal`。原 `Campaign.Signal` 仍接收原始事件。`Campaign.Sound` → `CampaignSounds` → `CampaignMixer` 共享总音量、音效、静音、设备恢复和 2+4 声部。不另存偏好。提示条与设备无关，显示最近五项各 84 拍，沿用原桩阵整段预警带和结算面板。[逐次文字证据](feedback.csv) 每条为一个提示，不是多目标同程重复播放声音。

## 离线验证

仓库根执行 `python -B -X utf8 .agents/plans/p4/prep/P70/check.py`。依赖 P38、P39–41、G08/G09 夹具、Python、.NET 8 及本机离线托管引用。每次在个人临时区新建副本。最近一次 `run-9emp7h_e/Project`，C# 9 编译通过，仅 M4Game 原有三条 CS0169。证据清单摘要 `5e02f833f8cc7291d684a2e758d6d0a985c8e6a72286f0f82d0c35d30aa9510a`。

- 21 个键全部触发，PCM 重生成一致、首尾归零；仅本包声音按两条预警和四条普通声部相加的最坏绝对峰值上限 0.95。总静音、音效静音、总音量零、音效零、暂停、失焦、无设备及恢复通过，音乐静音不影响音效。另验失焦清宠不遗留取消音。
- P39 原 159 项通过，165 拍×4；群击 4 个实扣目标合 68 点、两程各一次命中音。回程挥空在 65 拍；无二按时 140 拍到期。原 `replay.csv` 原样一致。
- P41 双职×三套配装×原配/换招×三阵，36 正常与 36 静音重试提示逐项一致；首轮 861 条逐敌实扣、48 个来箭预警、4 个护垒拦截，另 108 反例及六席边界通过。原 `matrix.csv`、`hits.csv`、`edges.csv`、`ticks.sha256` 逐字节一致。

未启 Unity/Player、未做真人听感与 HUD 像素验收、实体双机或正式同版验收。V12-Join 仍须在最终同版核对资源加载、混音相对响度、文字遮挡及实际放开的回响与终局入口。token 用量或压缩阈值不可读取，无法精确判断 90%。
