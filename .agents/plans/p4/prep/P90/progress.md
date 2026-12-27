# P90 · 七项可选冒险手记与跨镇指路 → V15

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。已交隔离预制，仅写 P90 包和 `.agents/tmp/p4-prep-p90/`，无正式候选改动、提交或发布。P88 已接 `wire.py`。

## 接入与行为

在未冻结的私有 `p4-prep-p数字` 或 `p4-v15-join` 工作副本中，先完成 P73 + P28（P78 已含）、P56 + `game.Sides` v15（P88.common）、P45 灯会公告（P84）。P88 的 `--extras` 已在三图和 P89 之后调用本包，勿再贴。独立调用 `python -B -X utf8 .agents/plans/p4/prep/P90/wire.py <副本>/Project` 或 `runpy.run_path('.agents/plans/p4/prep/P90/wire.py')['apply'](project)`，返回 12 个变动路径。先检查所有锚点、路径、重复文件和硬链接；冲突即停。两个新增类型与稳定 meta 由安装器写入 `Assets/Campaign/Runtime/Adventure`。只供审阅的现有文件差分见 [journal.patch](journal.patch)、[route.patch](route.patch)，不导入测试代码。

- [OptionalJournal.cs](Runtime/OptionalJournal.cs)：四处 `Rumors.Chapter(n).Done` 后各开放 `hunt:1…4`，同原址、同 `HasSeal/SealLabel` 的归灯、止轨、平潮、留刻。灯会在 P45 `Begin` 成功时只发现本项，P56 实际开牌后只发现已注册行程；均须 `EchoLedger.Open`，不要求终局首胜。`sail:mist_crossing`、`sail:lantern_walk`、`sail:mirror_hall` 分别用同角色 `MistSail`、`LanternUnlocked`、`MirrorBadge` 归档，显示插页与航灯、两景与节装、双影名牌。灯会入委托，其余入传闻与补遗。未发现无条目、不可追踪；完成后归已完成，不因未注册地图丢失已确认纪念。尚未完成的读牌发现与单选追踪都只留本次会话，重开须重读；手记无写档和领奖接口。
- [JournalRoute.cs](Runtime/JournalRoute.cs)：沿 P73 `TrackJournal` 单一追踪。在暮铃镇复用原址或南街阵真实脚点；在埠内，精英引回南阵，行程用原 `Flood` 连通区从牌位寻路。牌不占门号，预选目标行程后仍需确认，原灯会顺序和练习选项保留。关闭摆渡列表、练习和撤退保留目标；街上或埠内取消即清，完成时随已提交档刷新，断路时清指路并保留五门与回镇。原五门导航、传闻、组队仍各按既有准入互斥。

## 复验与边界

工程根 `python -B -X utf8 .agents/plans/p4/prep/P90/check.py`，需 Python、Pillow、.NET 8、G08 原 C# 9 托管引用。重建 J30 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c` + P78 `f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50` 必需子集，调 P88.common(15) 和 P84。每次生成新目录，核对 [inputs.sha256](inputs.sha256)（相对 `.agents`）、[before.sha256](before.sha256)、[changes.sha256](changes.sha256)（相对副本）、[results.txt](results.txt)。`book-kw2t6ik1` 证据 [evidence.sha256](evidence.sha256) 摘要 `dd1d177d742a046eb7b4fe799f6fabbaf1cb8b4c520bcd6a5675bc2ab80faa55`，输入及证据共 312 条已逐项读回。首次验证后段冲突无半写、重复安装拒绝、逐件回退一致、重新接线同摘要。回退实际交付时建议从接线前快照新建私有副本；若只退 P90，恢复上述 8 份既有脚本，移除两类型与各自 meta，无迁档。

累计三图另验：`python -B -X utf8 .agents/plans/p4/prep/P90/check.py --linked .agents/tmp/p4-prep-p88/preview/Project --pin 562b1faebed2b29ca019eaf33a134d24e4c9bfdc5d6612b066bba29b0c0ea55c`。这是 P88 `V15-Maps-Archives`（含 P80、P83、P84、P85.install_mirror + install_review、P89 与本包）。只读清单校验复制 301 项至 `book-vp31m3zx`，`linked.sha256` 摘要 `211027fa9f6fe1a83260788337b9276f894e86a81998e0dd7be868dcdb631999`，日志与上面完全一致。可改传已装 P90 的后续累计副本及其清单摘要，非 P85.apply 完整演武验收。

两基线每份各过 **2,272 + 778 = 3,050 项**。首轮原输入后端，P73 全部用例及双职四精英真实 `Tick` 攻击、原地撤退、锁写和重试、未读公告、仅灯会、缺行程、归档重开。次轮仅在 Probe 替换物理键盘端，双职 × 普通/桥/钟，真实两版镇图、候钟埠掩码和传送交互，七条详情与追踪/取消、原四址、18 趟跨镇预选和结算、长按、演武练习、撤退、写锁、重放与重开，另测断路五门和回镇。仅原三条 M4Game CS0169 警告。日志里的 J26 是复用 P73 用例的历史标签，实际输入见清单。

手记 IMGUI 以记录器执行，地图内移动用原寻路线段；主线与终局按 P73 合成进度。三航线使用验证 `IFerryVisit` 和合成胜败输入，实际 P57 `FinishSolo`、`Retry` 与写盘。未演三图完整战斗、双人结算、实体机、Unity/Player、真人或发布验收。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围在此交接。
