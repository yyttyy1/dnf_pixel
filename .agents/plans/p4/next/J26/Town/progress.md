# J26 · 暮铃镇与候钟埠 · 2026-12-26 上海

**开发候选双职五门与镇景离线通过。** `D:/dnf`，`master@0ae590c`。`.agents/tmp/p4-j26/Project` 五目录 2,165 项，旁置 `candidate.sha256` 的 SHA-256 为 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。本次有效原件 `V=.agents/tmp/p4-j26-town/verify-2v9porh1/`；原候选与私有副本前后逐件复算，`V/source.sha256` 与 `V/after.sha256` 同此指纹。仅在 V 用合成档；未启 Unity、Player，未改根工程、上游、候选或正式档，未提交。

- [规则日志](evidence/rules.log.txt) 1,060 条断言；[事件表](evidence/events.csv) 216 行数据，剑士 168、召唤师 48。两职 `paid-0…3` / `staff-win-0…3` 各自胜数和回响片 1→4，提示区分追斩/追令、精挡/精拦。剑士含败退、重试、写锁和断写恢复；两职终局跑完六阶段、首胜交班回南门 `(720,728)`，再战后存档逐字节相同。召唤两轮，含 `staff-handoff`、`staff-west`。
- 双职读档后再走五门，各次撤退均无收益。西两门 `(160,112)`、`(160,220)` 向西，东两门 `(480,220)`、`(480,112)` 向东，北院 `(320,140)` 向北；两职经南阵取消再确认，换回镇景 `(782,602)` 朝西，见 `verified-west`。缺图回退、600 ms 换图、改键长按、换席写锁、三路镇内 12 站与南街阵、迟补隐藏事件均通过。
- [补测](TownExtra.cs.in) 从候选实际 `QuayHud()` 记录框位。两职抵埠、回阵中心、可走南缘（y=224/280/300）在 1280×720 下均留出 `x=[538,765)`；[回镇牌](../../J41/source/quay.py) 含挂柱占 `x=[580,700), y=[604,658)`，左右余 42、65 px。底栏、文字、按钮及确认窗均不压牌。
- [镇景核对](evidence/art.txt)：六人各 24 帧脚点、UV、遮挡、名字、点击和肖像回退；名牌最小净距 3 px，24 组装修画面互异，9 件源图一致，两种桥状态回程通道通过。此次生成的[镇景](../../J43/evidence/images/town.png)、[埠景](../../J43/evidence/images/quay.png)、[往返对照](../../J43/evidence/images/crossing.png) 与链接原图逐字节一致。叠图和绘制记录不代表实机；`PaintWalker` 只标位置，装备渲染与真人可读性另验。

从工程根运行 `python -B -X utf8 -u .agents/plans/p4/next/J26/Town/replay.py`。入口读取上述旁置清单，复用 [J43/run.py](../../J43/run.py) 的 `--project --pin --dual`，在 `p4-j26-town` 新建私有入口和验证目录。先前两次仅探针编译缺依赖，现补入同版 `j52/SummonPose`、`j52/SignalTable` 和 `hero/BattleHeroPose`，保留原战斗实现。运行源码 [182 份编译](evidence/compile.log.txt) 只有三条 CS0169；[探针输入](evidence/compiled.sha256) 107/107 已复核。见[原件清单](evidence/originals.sha256)（相对 V）及[交付指纹](evidence.sha256)（相对本包）。

token 用量或压缩阈值不可读取，无法精确判断 90%。
