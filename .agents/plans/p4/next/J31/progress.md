# J31 · v0.9 正式远征双端对账 · 2026-12-26 上海

**开发回环 30/30 通过。** `SS` 双剑、`SM` 剑召、`MM` 双召，各用五种网络/回程脚本，每种脚本先由本地客户端 0 开房，再保留双方原档、角色及 ID 改由客户端 1 开房。共 15 对档、30 名角色、30 间房；稳定席号按双方 ID 排序决定。每间房先无输入战败，双方用重试键投票，必须换局号。胜局必须逐席看全六段、各换位两次并对核心造成伤害；在胜败终帧及回厅同步点，两端帧、局号、快照版本和末序号一致。无阻断、坏档或重复结算。

|工况|房间|战败→重试|胜利→回厅|短断恢复|观测|
|---|---:|---:|---:|---:|---|
|normal|6|6|6|0|TCP 直连，未注入延迟|
|rtt120|6|6|6|0|模拟双向各 60 ms，单向实际排队 7–8 tick，均值 7.19882 tick|
|jitter|6|6|6|0|模拟双向各 60 ± 35 ms，FIFO 实际排队 3–12 tick|
|drop|6|6|6|18|战斗第二阶段、胜利已出票未写档、已写档未确认各短断一次，32–40 tick 后恢复并完成同步|
|returns|6|6|18|0|同一连接连续三次走南阵、进候钟埠、北门开战、回厅|

**资源与凭据。** 两席每房同帧向房主世界申请修桥，再共同重发一次。120 个请求只成功交付 30 次，每次只扣房主 1 根 `bell_cord`；另一端档案字节不变。第二房主继承上一房间末档，两席修各自的桥。30 场战败无票无写档。42 场胜利各留一笔有序双席 `.win`，84 张票及 `.ack` 可按原始席次、局号、角色、`ending:ENDGAME_TRIAL` 逐一核对。30 次个人首胜先试本地写锁，解锁才写入唯一结局键及世界标志；另 54 次个人重胜不重写。重放同票均为 `AlreadyCompleted`。每次回镇重开 `Campaign`，v6 主档与内存相符。首胜交班落 `(720,728)`，普通回镇 `(782,602)`。对账比较整个档案，经验、金币、回响、物品、装备及技能均无额外变化。

## 复验

项目根 `D:/dnf`，`master@0ae590c`；Windows、Python 3.13.2、.NET SDK 8.0.408 / Runtime 8.0.15。先备齐原冻结包 `.agents/tmp/p4-j30/Project`、旁边的 `candidate.sha256`、`compiled.sha256` 及列出的探针输入，再从根目录执行：

```powershell
python -B .agents/plans/p4/next/J31/verify.py
python -B .agents/plans/p4/next/J31/run.py
```

第一条只读，核清单并独立复算归档。第二条新建 `.agents/tmp/p4-j31/run-*/`，编译、跑全矩阵、复查上游并复算新记录。单独排障可加参数 `SM drop` 只跑该组合的两次开房，不能用作整批验收。若遇失败，退出码非零，按所打印的工作目录、最后通过的 `case` 和事件定位，不改候选；开发阻断交龙退 J30。J31 没有安装改动，回退沿用 J30 原件。

- [冻结候选](../J30/progress.md)：`candidate.sha256` 摘要 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`，2,235 项。`compiled.sha256` 摘要 `7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba`，149 项。`Campaign.json` 摘要 `0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096`。同版 `0.9-J30 / DuskHall1 / E2 / 120 Hz / v6`。
- [run.py](run.py) 复用 J30 的 `probe.py` 编译输入与渲染替身、`Probe.cs` 的选角、F3 大厅、准备、换图与退组。仅替换测试驱动入口，原运行时代码只读。每端一套 `M4Game`、独立合成档及 `LanPeer`，同一进程内走 `127.0.0.1` 动态端口的实际 TCP。Lv50 档用 `RaidProfiles`，种子 103、锻造盐 19、同名角色、客户端 0/1 分别用 `build_a/b`；战局种子按 `ExpeditionHall` 取 `BitConverter.ToUInt64(Guid.ParseExact(room,"N").ToByteArray(),0)`。每席用自己接受的视图生成 `RaidPilot` 输入，经 `ExpeditionIntent` 编码与按键边沿过滤进入 `ExpeditionLink`。
- [Delay.cs](Delay.cs) 在大厅握手前接入不解包的双向 TCP 中继，抖动种子上行 7、下行 61。模拟时间用 120 Hz，`delayMs` 为目标往返，`minTicks/maxTicks/sumTicks/batches` 为单向字节批排队统计，`hostRtt/guestRtt` 为游戏时钟下最后一次协议观测，均非物理延时实测。短断为 `Interrupt()` 关闭客席连接，原 `QuaySeat` 自动重连；核恢复前清客机输入，原人、局号、票据及档案不变。
- [Matrix.cs](Matrix.cs) 在房主原 `Step` 回调前记录逐帧输入，在终帧与回厅主动发布并等待客席追到同一修订号。共享交付走 `RepairBridge` 请求，写档与重放走 `Claim`，确认走实际交互键。该驱动不覆盖真人键盘手感或渲染。

## 记录及交付边界

正式入口运行 `run-m2wdb1qd` 留档：30 房、72 局、1,980 条逐席观察、72,290 对逐帧输入。前一独立全矩阵 `run-c1u57b1u` 也通过（72,120 对输入）。房间与战局编号、角色 ID、系统端口、网络时序及总帧数随运行变化，复验比较逐局约束。

- [matrix.csv](evidence/matrix.csv)：一房一行。`case=配队-工况-房主客户端`；`hostSeat` 是房主的稳定席号。`hSeq/gSeq` 对 `seenH/seenG`。
- [events-j31.csv](evidence/events-j31.csv)：`case+round+event+client` 查逐席结果、职业、构筑、资源、锁、凭据和档案摘要。`round=0` 为失败及重试投票，后续为胜局；`step-i-k` 表示客户端 i 首见第 k 段时同步取样双方，段从 0 计。
- [input.csv.gz](evidence/input.csv.gz)：`case+start+tick`；`start=1` 败局，后续胜局 `start=round+1`。`send0/1` 依客户端顺序，`appliedSeat0/1` 依稳定席号，按 `ExpeditionIntent` 位掩码解析。客席尚未见战斗或处于短断时客端样本可能为空。
- [settlement.zip](evidence/settlement.zip)：492 份合成 v6 关键快照及 42 份战果、84 份确认原件。[verify.py](verify.py) 核对同档换主、输入连续性、阶段、账本、重连与全档差分。[evidence.sha256](evidence.sha256) 覆盖脚本、说明与四份记录。

**实体双机：未验。** 仅本机开发结果可交 J33 预检。J35 前仍需 J34 同一发布包、J24-R 后的 J31-R 两台实体设备互换房主跑满 30 组并补切图和错奖复核；不能据此开放三人或四人。未运行 Unity 或 Player，未使用真实存档，未写根工程和共享记录，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
