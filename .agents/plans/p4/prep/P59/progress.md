# P59 · C1-U 误判与读招复演

2026-12-26 上海，D:/dnf，master@0ae590c。交龙 → C1-U。J26 的离线预制，正式复核等 J35 冻结及同版投诉输入。当前反例均为合成控制，未发现足以改数值或提示的证据。

从工程根运行（Python 标准库、.NET 8 SDK、项目现有 Unity 托管引用，C# 9；不启动编辑器）：

```powershell
python -B .agents/plans/p4/prep/P59/run.py --focus tap low 119
```

省略 `--focus 案号 模式 逻辑帧` 可只复验。参数示例 `road combo 41` 看预警首次采样、`interrupt stale 54` 看漏打断、`edge normal 123` 看边界、`tap low 123` 看同次接触的两种结果。帧从 1 起。每次只在 `.agents/tmp/p4-prep-p59/` 生成新目录；输出首行即路径。`record` 录真实物理键枚举与帧长，`replay` 新进程逐帧读带，物理键为合成输入。比较两次四张表及完整键带的 SHA256，再核随包 Evidence。`--record` 用于主动刷新 J26 证据，常规复验不加。

## 结果与定位

- 12 案、110 条带，每遍 18,504 逻辑帧、15,984 次输入采样。两进程逐字节一致。110 次预警请求，74 次进入混音器，36 次静音拒收；关音效、总静音与组合低帧分别经 `SettingsSession.Toggle / Save` 后重读。编译仅原 M4Game 三条 CS0169。
- 原始首章 C1-01 的 `road`：首级剑士，种子 20261224，攻击倍率 1.2、HP/MP 100，右移 120 拍。t41 锁线，t150 发起冲撞，t182 接触扣 24。判定前 X=569.9995；`PlayerHurt` 的 X=535.9995 是击退后位置。10 Hz 合并 12 拍时 t48 首次采到画面，锁定、出招、接触均未推迟。
- 其余 11 案为独立合成摆位，沿用真实敌人定义、AI、命令和事件。`inner/edge/outer` 用同一向下按键带，只将巡山偶初始纵轴相差一像素，实测脚点离轴 37、38、39；前两者 t123 各扣 24，39 躲过。`interrupt` t13 破势、t54 打断并撤警，未出招；`near` 同站位不操作，t123 扣 24。`block/perfect` 同帧接触分别普通挡/精挡、HP 无损。`stone/evade` 对照抛石矩形原地 t93 扣 22 和离开锁点无伤；`slam` 椭圆 t65 扣 24。
- [首差帧](Evidence/diff.csv)：98 个对照，94 个逻辑、事件和预警投影一致。4 个输入反例：改键后仍按旧键，`interrupt stale` t13、`perfect stale` t121 先丢命令；`tap low/combo` t119 单拍短按落在两次轮询之间，先丢 Guard，t123 才由精挡变为扣 24。`split` 半拍按下、下半拍松开，经过短按缓存仍精挡。反例说明采样可能导致表象差异，不证明真实设备漏键。
- [逐案总表](Evidence/cases.csv) 含构筑、首个可见逻辑帧和混音结果。[关键帧](Evidence/keyframes.csv) 含物理键、脚点、接触、伤害与事件。完整 `ticks.csv` 的 `lock` 保留最后一次锁定，`zone` 为真实解算入口的脚点、扫掠段/锁点及足点是否位于整张投影，`contact` 是进入受击处理，`hpBeforeAfterDelta` 为实际扣血。`mask/label` 为该逻辑拍可画内容，`render` 仅表示此拍恰为展示帧末；`events.csv` 保留原始事件数值和混音接受结果。`diff.csv` 各层首差，0 为无差，`sampledWarning` 仅比较展示帧采样，`mixerChanged` 仅指预警被混音器接收的次数有变。

## 接入、指纹与回退

`run.py` 先锁 `.agents/tmp/p4-j26/candidate.sha256`：`e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，取清单内 184 个[所用输入](Evidence/inputs.sha256)逐件验前后摘要，不代验整版。只在副本替代硬件适配器、编入 `Runtime/`，自动套用[观察点](Evidence/probe.patch)：`Campaign.Tick` 前后记录，`BattleSimulation.ResolveCharge/ResolveArea/ReceiveEnemyHit` 观察判定；`Campaign.Signal/AudioCue` 订阅事件。复用 `CampaignControls → InputRouter → AdventureSession → BattleSimulation` 和 `CampaignMixer`。从同版 `CombatSliceView.DrawWarning` 提取范围、裁剪与逐像素填充/双线循环，取 `ThreatStrip` 倒计时表达式；仅以本地值类型替代 Unity 数学和像素容器。`mask` 摘要含两层 RGBA，不是 GPU 截图。输入表 [cases.json](cases.json)，模式 normal=120 Hz、split=240、half=60、low=20、combo=10+改键+关音效；remap 右/下/格挡/破势改 L/I/J/K，restore 冲突拒绝后恢复并重读。

编译输入 [compile.sha256](Evidence/compile.sha256) 自身 SHA256 `be3fc9bcf050e400258e2498e84fcf38e03b9c3256c4e51c090d53b86b79b565`；两次独立构建（`j26-sterg_1i`、`j26-00z55gzw`）[输出清单](Evidence/trace.sha256) 同为 `004611c1724330e25efee48331923c655202216f9644744471370673e102dab3`。原始键带、完整轨迹、临时设置和编译产物只存个人临时区。

J35 若沿用同结构，可加 `--candidate j35 --pin <该版清单摘要>` 复跑；锚点、配置或预期变化先停查。仅覆盖首章单敌首轮、固定首级剑士；跨角色、多人、重叠攻击及后章特殊地面提示需另接对应数据。正式投诉须补齐同版种子、构筑、房间初态、映射和物理采样时间；按本包 `Fixture`、`Sample[]` 另录最小案例。未验真人、实机键盘、实际屏幕、听感、Unity/Player，未触真实档、上游、正式代码与提交。无补丁挂在游戏；回退只停用本包，丢弃个人临时副本。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本页交接。
