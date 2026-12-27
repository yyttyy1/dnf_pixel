# P76 · 后期集中取证工具 → J35

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。交 [capture.py](capture.py)、[表项](forms.py)、[单机复验](replay.py)。**四表只有空白预演，真人记录 0、实体双机记录 0，未签出 J35。** 不接入运行时。

## 复跑

项目根、Python 3.11+ 标准库。第一条每次在 `.agents/tmp/p4-prep-p76/` 新建独立 `auto-*`，只做单机自动检查；第二条示例为另取一个工程副本生成空表，目录已存在即停止。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P76/replay.py
python -B -X utf8 .agents/plans/p4/prep/P76/capture.py preview .agents/tmp/p4-prep-p76/preview-new --project .agents/tmp/p4-j30/Project --pin ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c
```

实跑 `auto-lrtica45`，退出 0。两份工程分别从父级 `candidate.sha256` 核独立摘要，再用 P20 `inventory` 全量核五目录。只读源，没有复制工程。清单改动须换锁重跑。

| 只读输入 | 逐件核对 | 清单 SHA-256 |
|---|---:|---|
| `.agents/tmp/p4-j30/Project` | 2,235 | `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` |
| `.agents/tmp/p4-prep-p74/export/prepared/Project` | 1,488 | `4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048` |

两版规则 SHA-256 `0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096`。原始矩阵及 P20/v1 依赖五项 SHA-256 固定于 `capture.py:PINS`，也写入每份 `candidate.json`。本机查看 [J30 空表](../../../../tmp/p4-prep-p76/j30-blank/) 与 [P74 空表](../../../../tmp/p4-prep-p76/p74-blank/)。两份均标为 `SOURCE_PREVIEW_ONLY`，各 68 行逐一检查实测栏全空、全部待验。旧目录重用、清单错锁、两版互读、预演签出均被拒。漏行、重复、单行错锁、缺列四次均拦截并恢复重读。另测 4 个计时向量（含 10 秒＋7 秒仅核分时、不限目标），2 个单端错版、13 个拓扑和身份反例；只在内存比较字段，不发起连接。用无执行内容的 P20 小夹具核错锁、错清单、改文件、合成包均拒绝，无正式记录。

## J34 → J35

须等 [P20](../P20/progress.md) 实际非开发包。`$package` 为含 `Player/` 的解压根或 ZIP，`$lock` 为同级有 `Player.sha256` 的 `release.json` 文件，`$pin` 必须取 **J34 另存的 release.json 摘要**。`new` 和 `check` 均调用 P20 只读 `verify`。不得用工程清单替代。生成仅限 P76 临时区直属新目录。J35 收集者可在获授权后把空表分给四组，按同一个 `candidate.json` 汇集原始记录到独立副本，`check` 只读该副本。示例中 `new` 只执行一次，`check` 等取证后执行。

```powershell
$tool = '.agents/plans/p4/prep/P76/capture.py'
$forms = '.agents/tmp/p4-prep-p76/j34-round1'
python -B -X utf8 $tool new $forms --package $package --lock $lock --pin $pin
python -B -X utf8 $tool check $forms --package $package --lock $lock --pin $pin
```

- **J08 6 行**：普通、桥、钟 × 默认键与改键。无讲解撤回、首次接战、读招、空转秒和原因、主动反制、失败回访、普通胜利后补救、重启灯景与再出门。
- **J18 28 行**：[既有真人 20 项](../../../m4/m4-human-acceptance/acceptance-matrix.csv)逐行保留四个说明字段，舍弃原表多余尾空单元格及占位值。加三构筑同一遭遇、无档全程、专注与放松双向切换、干净设备、显示、设置。`journey` 主线＋可选＋回响等于实际计时，未进行的可选或回响记 0；`switch` 两项均实际体验，合计等于该次切换体验计时。两行独立计时，不互相累加。**30+30 只作目标**，不得用目标时长回填。首领空转可以为 0，要留观察依据。
- **J24-R 4 行先做**：直连、抖动各互换房主；练习破盾、救援、再战、退厅、重组，双方材料与权益对照，战役写入次数为零。
- **J31-R 30 行后做**：只沿用 [J31 矩阵](../../next/J31/evidence/matrix.csv) 的用例、配队、工况与房主方向。SS 双剑、SM 剑召、MM 双召，正常、120 ms、抖动、三处短断、反复返厅，每组互换房主。每房独立，须有六阶段输入、换图和双方凭据复核；核共享扣一次、错奖为零，returns 三胜三返，其余一胜一返，drop 至少恢复三次。实际链路与模拟条件分开叙述。

保持 CSV UTF-8、表头、行序、前七列不变。逐行看 `本行必填`，秒数和次数填非负整数。实测性质为 `真人单机` 或 `实体双机`；签名与设备只记能在现场复核的独立代号。每端 `玩家清单A/B` 填该机实际核过的 Player.sha256 文件摘要，与锁内 `manifest_sha256` 一致。各端附件放在表旁 `附件/`，填单层文件名（字母、汉字、数字、空格、下划线或短横线加扩展名）及文件小写 SHA-256。双机需两端独立附件、同一对固定设备代号 A/B、两条不同的私网 IPv4 或 ULA 地址、实际房主设备代号。结果由真人填写，只有 `通过` 且阻断、坏档、重领均零才可进入复核；失败在问题编号、备注及附件留步骤、期望、实得与复验。空白或不符返回非零，结构齐备只提示待人工复核。

**待验与回退**：缺真实 J34 包、签名、实机输入、设备听感及实体链路。字段和附件摘要不能证明实物或内容真实；J35 另核两台实机身份、验收顺序、双方日志、签名、问题闭环及同版 J34/G12/P22。未进行 Unity、Player、真人、双机、真实档、外联、发布或提交。版本变化保留旧证据，另取新锁、新目录重验；停用工具无需回滚工程。只写 P76 两区。token 用量或压缩阈值不可读取，无法精确判断 90%；本页兼独占范围交接。
