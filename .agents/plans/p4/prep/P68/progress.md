# P68 · 百工灯会拟音和静音指路

2026-12-26 上海，D:/dnf，master@0ae590c。交 V14-Join 的隔离预制包；[本地试听](audition.html)、[音色表与指纹](bank.csv)、[实际事件与提示](events.csv)、[复验结果](results.txt)、[输入指纹](inputs.sha256)。未改根工程、上游、真档或共享记录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。

`forge.py` 从固定种子的滤波噪声、非谐振动与碰撞包络生成 12 个 48 kHz / 16 位单声道 PCM WAV，全部为原创短拟音，无采样输入。街上轮声按前进距离触发，停靠前留制动空隙，离车或停下不续播；铜叶台颤响、纸鸢台振纸。剪影狸有抓袋预警、偷火、夺回和扑击锁向；灯罩傀有封火、举罩锁向、开罩和背侧取火。开罩窗口与取回灯芯分开。偷火与夺回同拍只响夺回。脱离、失败、重试、举灯返程只停巡灯声。

`Runtime/LanternAudio.cs` 实现 P46 的 `M4Game.LanternSound(route,duel,beat)`。`LanternCues.Observe` 只读结算后的灯台与 `LanternDuel`，每次至多一个 `(id,ms)`；ms 是预警距离判定的时间，抓袋 800、狸扑 600（P47 私有 `PounceTicks=72`）、举罩 900，音长另见 `bank.csv`。P47 时序变更需复查。音效进入 `CampaignSounds.Queue`，沿用 2 个预警位、4 个普通位与本机音量、静音、失焦机制。`LanternGuide.Hint` 在 P46 的主提示后显示灯车、灯台、真身或傀儡背侧相对玩家的屏幕方向；狸扑显示向上/向下避让或已离开。保留 P46 的风标、侧光、警戒框、四态与改键提示。方向文字与声音输出独立。

## 接入与回退

正式次序遵循 [links.csv](../../journey/future/links.csv)：V13 冻结副本保留 P56，接 P46（含 P47）后，运行 `python .agents/plans/p4/prep/P68/apply.py .agents/tmp/p4-v14-join/Project`。只在隔离副本使用；已有依赖勿重复接。新增 3 个 Runtime 源和 12 个 `Resources/CampaignSounds/Lantern*.wav` 及 meta，改 `Adventure/SoundBank.cs` 的 Info 默认分支前、`CampaignSounds.cs` 的 StopPulse 后、`LanternVisit.cs` 的主提示及 Dispose。总计 33 个路径，锚点漂移、重复 ID 或已有目标拒写。P45 的保存回调不在差分内。后续由 V14-Join 用同版重跑；回退时重建 P68 前副本，跳过本包，保留原 P46 可选 partial 声音钩子。无存档字段变更。

## 复验

根目录执行 `python .agents/plans/p4/prep/P68/check.py`。需要本机 Python 3.13、P46 原有 Pillow 依赖、.NET 8 SDK 和 J26 编译引用。仅写 `.agents/tmp/p4-prep-p68/` 新副本；`--record` 仅用于本包维护者重新冻结已核对输入、结果和轨迹。`python .agents/plans/p4/prep/P68/forge.py` 可重新生成本包音效与 `bank.csv`，通常复验无需执行。

- 核 J26 `candidate.sha256` 为 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，校验所用源码、配置、导入模板并锁 P46/P47/P56。实际 C# 9 合编 197 源通过，J26 `M4Game` 原有三项 CS0169。重复安装拒绝且输出不变。12 声逐字节重建、端点、直流偏移、RMS、峰值、时长与落位指纹通过，试听页 12 个链接对应全组。
- 双职 × 两序 × 守住、追回、失守后取火 12 局，使用真实 `LanternRun`、动作、判定、`CampaignSounds`、`CampaignMixer` 和 `AudioPrefs`，由 `Checks/Output.cs` 替代 Unity 播放设备记录播放请求。相同输入再跑总静音、仅关音效、无设备、无回调，共 48 次，71,624 个状态与 HUD 提示逐帧一致，12 声全部触发。另过同拍争火 4 局、闲置败退重试 4 局、写锁再交、重复通知、离场保留其他 UI 声、失焦暂停、音量与缺音回退。583 条出声记录含反例；F8 是改键夹具。仅巡灯音效按 12 局逐拍相加，满增益最高 0.3487 FS。
- 未运行 Unity、Player 或真实声卡，未验证实际播放帧合并、混入音乐和其他音效后的听感、HUD 视觉可读性与真人静音操作。尚非 V14 冻结版签收。
