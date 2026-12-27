# J07 同版离线回放

2026-12-26 上海，**候选同版离线通过**。五目录 1,787 文件，运行前后 SHA-256 均为 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。正式回放输入 `b070aa14948140c107b02ae4049f0a58df651c1594fa17e9bed325eba9d233d0`；本机 `.agents/tmp/p4-j07-replay/run-ufdbcmuh/`，旧下单时点的失败日志在同级 `run-aj733040/`，两次候选清单字节一致。

- [日志摘录](evidence.txt)：白石 `Z / →` 与 `V / T` 各首胜 1 次，绕路、撤退与写锁未发奖。普通、桥、钟及混线均以 1,880 经验转入二章；勘察后补打不重发经验。三路败退后回访撞墙各 +80 经验，90 级桥路回访 +0。取消修复、锁写、回读与重试通过。
- [72/72 路](results.csv)：guard、flow、chase 各 24 路，均到 90 级、36 笔权益，普通 16 房、桥钟各 14 房，结局重战和坏档备份恢复通过。原始 CSV SHA-256 `4d4c68152af4961efe012a0a44c4e03234ce2d23033001a593af579af80d473b`。
- [288/288 条分章观测](visibility.csv)：C1 的 72 条均有 228 tick 二相、1 次预警、0 次二相出招起始；C2–C4 各条均有 2 次二相出招起始。只说明采样到的战斗状态，首章不能由这趟快杀推断已实际触发专招判定。原始 CSV SHA-256 `959f10e99639562a4148ac737cf508eda52db70234cd6593f45dc955dc6bb4a5`。

在 `D:/dnf` 用 Python 3.12+、PowerShell 7.4+ 运行。候选限 `.agents/tmp/p4-j07/Project`，省略参数也使用该路径。

```powershell
python -B .agents/plans/p4/next/J07/Replay/run.py --candidate .agents/tmp/p4-j07/Project
```

输出在 `.agents/tmp/p4-j07-replay/run-*/`。`candidate.sha256` 按 J07 的 Assets、Config、Packages、ProjectSettings、Tools 五目录算法生成，回放后再次核对；`inputs.sha256` 记录临时副本的规则源、掩码、配置、夹具和脚本。`trail.log` 与 `routeqa.log` 为两个独立进程原始结果；成功时 `pass.txt` 给出候选摘要及 `matrix/` 路径。失败保留日志，无通过标志。对照主候选指纹，不能用旧日志替新候选验收。

- 白石：沿用 J01 `Checks/TrailProbe.cs` 及其从 HUD 提取回调的方法，走真实 `WorldDriver`、两张掩码、默认与改键两组模拟输入，含绕路、撤回、锁写重试与重读。临时夹具改用 `V / T`，额外断言 `Q` 仍属高跳且与交互冲突。
- 全程：复制 `routeqa/run.ps1 -Integrated`，只为其编译列表补 `Features/j01/WhiteStoneTrail.cs`，保留 campaign、routes、rescue、matrix 四阶段及其原有 `Q → V` 测试改键。原矩阵在镇内以 `Confirm` 启动首战；白石入口由上一项另测。按构筑、首章路径、后三章岔路检查 72 个唯一组合、36 笔权益、16/14 房及 288 行分章观测。机制帧数为零可记录，未据此推断真人看到或掌握反制。
- 制作时点：固定种子 `20261224` 三路守门人首胜均可能取得灰铸胸甲。实际旧 `rescue/late` 桥路已掉该件，章末做完长剑、战靴只余 3 矿 2 木，G02 预留强化费用后不能再造同款。临时 `RescueProbe.cs` 和 `Matrix.cs` 在 late 及全矩阵把唯一的 `C1-03:craft:ashguard_mail` 移至简报后、接战前，依旧调用真实 `Craft` 并要求成功，新增未持有、请求和成品各一次、未提前装备的检查。章末装备、其他配方及战斗和结算断言照旧。旧时点不算通过。

仅离线回放。独立合成档与改键只在本轮临时副本；不启动 Unity 或 Player，不替代 J08 真人测试。token 用量或压缩阈值不可读取，无法精确判断 90%；项目交接由主会话统一保存。
