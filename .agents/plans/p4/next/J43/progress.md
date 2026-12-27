# J43 · 暮铃镇与候钟埠离线核验 · 2026-12-26 上海

**J43 独立开发包可交 J26。** `D:/dnf`，`master@0ae590c`。本次只核实和归档原件，未重做主体、重跑战斗、改候选或玩家档，未启动 Unity / Player，未提交。J25 终版、J50、J51、J52 与城镇合流后的双职同版验证归 J26。

## 原件及差分

`T=.agents/tmp/p4-j43/`，`V=T/verify-hkairh7d/`。从 J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 的 1,994 项叠入 J22 → J39/J40 → J42（含 J41、P01/P02）。[候选清单](evidence/candidate.sha256) SHA-256 **`628ff87bf52bab4fbdd73646a820e5de28c76dc551ecc9e2036d1510a0276b73`**。逐件复算 `T/Project/` 和 `V/Project/` 各 2,038/2,038 相符，无额外文件；`V/source.sha256`、`V/after.sha256` 与 `T/candidate.sha256` 完全一致。

- [changes.sha256](changes.sha256) 正好是 J23 到 J43 的全部 61 项差异。按 [merge.py](merge.py) 的方式在内存重算 17 处 C# 文件差分，逐字节等于 [J43.patch](J43.patch)；[overlay](overlay/) 新增 44 项全部匹配。`T/patch-ca4ct9pj/Project/` 保留逆贴后的 1,994 项 J23 原件及 44 项新增，不能当成干净的 J23。
- 原 [编译日志](evidence/compile.log.txt) 和 `V/compile.rsp` 对应 169 份运行源码，只有 `M4Game` 三条 CS0169，战役和探针 DLL 均在。核对 [探针输入](evidence/compiled.sha256) 101/101。最终 [run.py](run.py)（`caf92fccd3e71e1fb571679812dc30bd3e8e2934a1a93fe2854bb076e5ce2658`）晚于原跑件；将其 `probe` 的文件写入截到内存，编译前停止，12/12 个生成物与 V 完全相同，含 `Check.cs`、`Recorder.cs`、`compiled.sha256`、`probe.rsp`。V 自带 `run.py` 是 J16 的夹具副本，入口要用本包根的 `run.py`。

## 已有结果

- [原规则日志](evidence/rules.log.txt) 末行 `J43 PASS assertions=800`。[事件表](evidence/events.csv) 151 行数据：剑士 150，召唤师 1（仅 `summoner-seat`）。剑士四场回响 `paid-0…3` 胜数与回响片同步 1→4；终局六阶段、交班、重试与不重复结算。五门各两次撤退检查同门落点、朝向及无收益。零隐藏交班后补救塔墙、原址三谜题写锁重试，镇志 `Keep → Shift → Full`，回响仍为 4。
- 同次记录覆盖 12 站与南街阵、工坊轨铜、未选/桥/钟、24 组装修、改键和长按、缺图原子回退、旧档 v5 90 级迁至 v6 50 级、换席写锁、六名居民各 24 帧的脚点/遮挡/名字/点击与肖像回退。
- [叠图检测](evidence/images/art.txt) · [暮铃镇](evidence/images/town.png) · [候钟埠](evidence/images/quay.png) · [往返对照](evidence/images/crossing.png)。用最终 [overlay.py](overlay.py) 在内存核对，三图像素与原件一致；9 项源图与资源相同、居民 144 帧、名牌最小净距 3 px、24 种镇景有差异、两种桥状态检查落点及回程通道。仅离线叠图和绘制调用记录，实机画面及真人体验待验。
- `T/anchor-w9vsx13k/` 有 `EchoPilot.cs`，但 `TrialCueHud.cs` 与 J25 终版不同；`T/anchor-5hfcgpv2/` 有 J50 `Walker.cs` 绘制替身。两处生成物各 13/13 与最终入口的对应分支相同，编译输入分别 103/103、102/102 相符。两处均只有编译产物，无 `rules.log` 或 `events.csv`，不能据此判双职五门或手持外观通过。

## J26 接入及回退

依 [J52 顺序](../J52/progress.md)，在全新私有开发副本按 J50 → J51 → `J52/join.py` 叠 J25 终版 `5ed7cac7…102a7d` → `J52/apply.py --lab`，然后运行下列第一条。`--joined` 需要本机 J23 与 J43 原件；按共同祖先嫁接，保留职业教学，按职业改回响提示，底栏左右分开给南侧回阵标志留出中间区域。勿重贴 J22/J39/J40/J42、直接套独立补丁或用整份 J43 覆盖合流版。仅干净 J23 私有副本单装时才省略 `--joined`。

```powershell
python -B -X utf8 .agents/plans/p4/next/J43/apply.py .agents/tmp/p4-j26/development/Project --joined
```

接齐 P07 等剩余项后，由 J26 将最终五目录清单锁在 `Project` 同级 `candidate.sha256`，再从工程根执行：

```powershell
$j26Pin = (Get-FileHash -Algorithm SHA256 -LiteralPath .agents/tmp/p4-j26/development/candidate.sha256).Hash.ToLowerInvariant()
python -B -X utf8 .agents/plans/p4/next/J43/run.py --project .agents/tmp/p4-j26/development/Project --pin $j26Pin --dual
```

入口另建 `T/verify-*/`，应核对前后指纹、`rules.log`、`events.csv`，尤其 [Dual.cs.in](Dual.cs.in) 的 `staff-win-0…3`、`staff-handoff`、`staff-west` 与六阶段两轮；另查南侧回阵提示可读性。`PaintWalker` 只记位置标记，J50–52 的真实分层、换装和握点须另验。遇到锚点漂移或验证失败，放弃该私有副本，从合流前只读版本重新复制五目录，不向合流版逆贴独立补丁。

[归档清单](evidence.sha256) 路径相对本包；[原件索引](evidence/originals.sha256) 路径相对 T。两份 `.log` 归档改用 `.log.txt`，内容原样保存。token 用量或压缩阈值不可读取，无法精确判断 90%。
