# J26 · 剑士四章实战 · 2026-12-26 上海

**同版剑士 72/72 通过，独立进程按键复放 72/72 一致。** 开发候选 `.agents/tmp/p4-j26/Project/` 的 Assets、Config、Packages、ProjectSettings、Tools 共 2,165 项，运行前后复核与 [candidate.sha256 快照](evidence/source.sha256) 一致，摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。本轮目录 `.agents/tmp/p4-j26-routes/run-_nhf17rc/`，联编 182 个候选源、五个测试源，三处既有 M4Game 未使用字段警告。合成档、输入绑定和编译产物仅存在本包临时目录。

- [主线结果](evidence/results.csv)：`chase/build_a`、`guard/build_b`、`flow/build_c` 各 24 路，每套都跑普通、修桥、修钟和后三章 AAA 至 BBB 全组合。普通 24 × 16 场，桥钟各 24 × 14 场；单轮共 [1,056 场主线实战](evidence/fights.csv)，不含终局。逐房确认一次通关、清敌、对应选路和战斗计数。
- [章末](evidence/chapters.csv)均为 10 / 20 / 35 / 50 级，累计 1,880 / 17,043 / 44,236 / 76,433 XP。[权益](evidence/ledger.csv) 2,448 笔、每路 36 项，共 2,592 项；普通 36 笔，桥钟各 33 笔，勘察合付 4 项且没有两间跳过战斗的首胜标记。每笔主档重读；含修复与终局等共 2,856 次重读，整备 2,160 次。
- [首领 288 场](evidence/bosses.csv)：四章均实测切相、二相专招预警和启动、击杀与收尾，切相和击杀时点、入场等级、攻击倍率和生命上限吻合 G50。新生成的主线汇总、权益和 [3,288 条首领信号](evidence/signals.csv) 三表与 G50 `run-owcmcczq/check-qp6dp109/outputs.sha256` 对应项逐字节相同。这里观测的是规则信号，未插桩观测碰撞判定或复跑 J17 额外定向组。
- [终局](evidence/trials.csv)：每路先撤回 25 拍的试炼，不结算；再打首胜与再战各六阶段，共 864 段。按构筑依次为每场 1,953 / 1,951 / 2,111 拍。首胜确认前不写，持写锁两次确认不变，解锁后仅增结局标记；重读《留门》后再战无新凭据，主档、备份、内存编码均原样。

[统计](evidence/summary.json) · [输入清单](evidence/inputs.sha256) `c02e807f5e5187e5b19dae94d34b8e27d8518ad04cea28e88c564df8426c52d9` · [两进程相同的六项输出](evidence/outputs.sha256) `b2df96f0e24050469d9fc195e895145b7f5f36019ad2366f7f0e3798855eac29` · [16 项交付清单](evidence.sha256) `62b44f264a63cada21e0350e311258fc06eb1b9fecfce36cd2111a7ec002df61`。每轮 [按键](evidence/keys.bin.gz) 解压后共 1,507,164 拍（主线 1,216,644、终局 288,720、撤回 1,800），每拍六字节，按小端 `int8 x / int8 y / int32 InputKey` 排列；依 `results.csv` 顺序，每路依次主线逐房、试炼撤回、首胜、再战。两轮未合并计数。

复跑（`D:/dnf`，Python 3.13、.NET 8 SDK、Unity 托管引用，默认 `D:/Unity/2022.3.62f3/Editor`，可设 `UNITY_EDITOR_DIR`）。新运行把第二行参数换成首行打印的新目录名；`verify.py` 默认只写临时目录，`--publish` 才归档至本包。候选变更须两行同时加 `--pin <新摘要>`，重跑全部。

```powershell
python -B -X utf8 .agents/plans/p4/next/J26/Routes/run.py
python -B -X utf8 .agents/plans/p4/next/J26/Routes/verify.py run-_nhf17rc
```

复用 J17/Matrix 行程及 J16/Checks 整备逻辑，读 `plans/m4` 的原始三套整备指令、战斗和试炼脚本；只取其指令，不引用旧等级、旧档、旧输出。门槛和权益采用 J25/Replay 的 50 级剑士对照。新档均为剑士，种子 20261224，默认旧剑；跳过所有隐藏，无可选补刷。以战役 `OpenSite / PickSiteRow` 操作选路和修复，白石前场用 `Trail.Move / UseTrailStop`，按原服务制作、穿戴、升阶、装技能，试炼用 `ReadSummit / StartSoloTrial`。键盘边沿取 J25/Replay 测试桩，攻击和移动经 `InputRouter → CampaignControls.Frame → Campaign.Tick`，每拍 1/120 秒。首轮根据战场状态按键，复放仅消费逐拍键值。两轮均使用独立的新档。

范围限离线规则。未测试实体键盘、画面、传送阵和结局菜单寻路、Unity/Player、真人、双机或发布条件。无产品改动，回退停用本夹具即可。未改候选、其他包、根工程或玩家档。`master@0ae590c` 未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在本文件交接。
