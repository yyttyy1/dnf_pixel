# J25 / Echo · 双职业 50 级单人回响

2026-12-26 上海，D:/dnf `master@0ae590c`。增量包已定稿并在 J25 组装版验证。只写本目录和 `.agents/tmp/p4-j25-echo/`；根工程、J23、J25 组装版均未改动。未接触玩家档、未启动 Unity/Player、未提交。当前的组装指纹不代替 J25 随后的锁版和 J26 同版复验。

## 工程接口

- [Echo.patch](Echo.patch) 是工程相对路径增量，SHA-256 `73dc93f9e54758e036b2bf7d92dfaf857ab57f3ad0cee1be71f20ef0ba7adf5f`。在 J23 终版的隔离副本内执行 `git apply --check D:/dnf/.agents/plans/p4/next/J25/Echo/Echo.patch`，再 `git apply D:/dnf/.agents/plans/p4/next/J25/Echo/Echo.patch`。四文件输出见 [changes.sha256](changes.sha256)。不要复制测试 C# 到运行时。J25 主包负责菜单开放、输入和首领共享判定；Skills 包负责四招与冷却；J42 的 `EchoHuntHud` 标路替换排在本补丁后。
- `EchoLedger.Open` 支持剑士和召唤师。两职均要求 50 级、`clear:C4-04`、`c4_c04_boss`、`c4_q05_close`；不依赖图样、路线和反制。`Campaign.EnterEcho(0..3)` 在登记战斗状态前读取一次构筑和 F/G/H 快照；召唤师若缺失手击，则安全退回。`Room.StartEncounter` 后、首拍前仅调用一次 `SummonGear.Attach`。重试沿原构筑更换契约和装备观察者。`LeaveEcho` 清输入和伙伴，避免主动撤回留下待发指令。挑战和装备说明沿 `SummonGrowth.Caption` 适配职业。
- J43/J26 继续调用 J42 既有同门接口：开战成功才记入场门，败退 `Retry()` 原地重打，主动撤回 `Leave()`，已到账 `Confirm()` 出门，`Pending` 时 `Confirm()` 只补结算，不切图。J42 自行保留门号、标路和返场坐标；本包不写地图。原 G05 凭据、七图样和随机算法无差分。G09/J43 可把 [EchoPilot.cs](EchoPilot.cs) **仅加入测试编译清单**，每场及重试新建 `var ai = new EchoPilot();`，逐拍 `game.Tick(ai.Read(game, tick));`，从 0 计拍、`game.Running` 为假即停。可传第三参 `true` 尝试四种反制。构造合成法杖等装备详见 [EchoCheck.cs](EchoCheck.cs) 的 `Seed()`。

## 可复验证据

从工程根运行 `python -X utf8 -B .agents/plans/p4/next/J25/Echo/check.py`。已合版加 `--joined .agents/tmp/p4-j25/Project --pin 05179cfd2ce05b01b78350575a9c7758ba6e35ce248d914610c4084b320cf62e`；下游锁版用其五目录清单摘要。脚本前后重算五目录，编译副本用 .NET 8 / C# 9 和本机 Unity 程序集，替换物理键盘，保留实际路由、AI、模拟器、档案服务。仅有 `M4Game` 三个既有 CS0169。两次运行的原始按键、事件和结果各六份 CSV 均逐字节一致。

| 输入 | 隔离输出 | 编译输入（含 JSON） | 首跑断言 / 录制拍数 |
| --- | --- | ---: | ---: |
| J23 1,994 项 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` + Echo | [run-9j4lqqfo](evidence/single/run.txt) | 167 | 665 / 36,932 |
| J25 组装版 1,998 项 `05179cfd…cf62e`，含四招 | [run-r_7n4_cz](evidence/joined/run.txt) | 169 | 707 / 35,956 |

两套的 [剑士记录](evidence/joined/outputs.sha256) 均与另编的 [未打补丁 J23](evidence/single/sword.sha256) 三份 CSV 相同。J25 组装版 [召唤回放](evidence/joined/summoner-results.csv) 和 [剑士回放](evidence/joined/swordsman-results.csv) 各四门反制成功，山道再战不反制也可领取。另用 `EchoPilot.Read` 各跑四场，双职 8/8 胜，不计入录制拍数。合成档已具四章权益，走 C2-B / C3-A / C4-B；这不是从新档成长验证。

- [召唤事件](evidence/joined/summoner-events.csv)：5 胜共 120 条指令、64 次伙伴命中、10 次合击；5 个首领均由伙伴尾刀，每场只有一个归属 `player` 的首领死亡和一个清房事件。装备观察者计数与逐局命令、伙伴攻击、合击、护阵一致。另核手击回蓝、追令返冷却各一次，失焦保留消耗与冷却，换预设后旧属性不生效。装备夹具首次固定前进 180 拍走过头，已改为按首领实距接近并断言高血后施放。
- 实际输入覆盖 F 改 K、旧 F 无效，K/G/H 发齐驱、回哨、落羽。锁定落羽即撤回，换 G 为镇场，重读后空过 40 拍无跨房命中，镇场可发。另核战中禁换装、败退不发奖、R 重试无宠无冷却。
- 真实 `.writer` 占用阻断第 2 胜登记，重按和撤回不改变收益，解锁后使用原凭据到账。用同次结算 `.bak` 的登记态另存合成档，重启后阻断第二笔兑付；解锁后序列化与原正常结算完全一致，重复登记和兑付均被拒。除 `echo` 外，结算不改变角色字段。原始文件在上述两个隔离输出的 `Project/record` 与 `Project/play`。本包 [17 项清单](evidence.sha256) 摘要 `8ccee60760ffa7d38c1798bb785146e031c14fc85898f5488d5ac8ebc8b4ea19`。

回退：弃用下游隔离副本，以 J23 固定清单和升级前独立档重建；已写召唤回响权益的合成档不得送回只允许剑士回响的旧版。地图实际进出、Unity 渲染、真人按键与平衡留 J43/J26 及后续验收。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本包保存阶段交接。
