# V14 · 百工灯会 · 2026-12-27 上海

`D:/dnf`，`master@cc5f7a28`。交龙、V15 及后续镇景合流：只读开发副本 `.agents/tmp/p4-game-v14/Project`，[候选清单](candidate.sha256) 1,836 件，SHA-256 `b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421`。唯一父版为 [V13](../V13/candidate.sha256) 1,769 件 `c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4`。[增量](delta.sha256) 改 9、新增 67，无删除。完整包 [overlay.zip](overlay.zip) 包含源码、资产及 meta；[代码差分](changes.patch) 在回退副本 `git apply --no-index --check` 通过。[16 项证据](evidence.sha256) SHA-256 `83768dbf9766cce390b66d231deeb49a18711e3012d18b143093d0f2ac38ff89`。

四章交付、50 级开放回响后，在暮铃镇公告栏读严砧和青棠的委托，可预览节装、预选巡灯次序，也可直接从南街阵到候钟埠，选摆渡牌的「巡灯街」。无需夜航、救人或终局首胜。靠近灯车引导至灯台，松开后再按交互点灯。铜叶先亮用侧光辨真身，纸鸢先亮看风标。可守住火、从剪影狸手中追回，或等灯罩傀举罩后绕背取火；倒下可重新引车。清场后亲手举灯返镇，首次一次解锁两景和青棠节装。回公告栏确认换景或换装，关灯和还原常装相互独立。

## 复建与交接

根目录执行，Python 3.12+。默认 [join.py](join.py) 读取 `.agents/tmp/p4-game-v13/Project` 及本包，在 `.agents/tmp/p4-game-v14/build-*/Project` 创建独立副本。如从 [Restore](../Restore/progress.md) 恢复，首行追加 `--parent ../P4-Game/V13/Project`。另可用 `--from-prep` 从 P88 `close/objects.zip` 提取 `V13 → V14` 净差分，保留当前入口和声音处理，核 P108 公告与合奏，另升 `ArchiveFence.ReaderVersion`。预制与增量两种路径均已得到上列候选指纹。

```powershell
python -B -X utf8 .agents/plans/p4/game/V14/join.py
python -B -X utf8 .agents/plans/p4/game/V14/check.py --project .agents/tmp/p4-game-v14/Project
```

复验另需本机原 V13、.NET 8、[离线引用](references.rsp)、J30 托管夹具和 [输入清单](inputs.sha256) 所列依赖（路径相对 `.agents`）。第二行可传新副本。`V15` 应从上述完整只读候选复制到自己的目录，同步升级 `M4Game` 的 `UpgradeAdventures`、`MarkFirstCampaign`、`SideStore` 与 `ArchiveFence.ReaderVersion` 14 → 15。保留委托 `Begin()` 成功后的 `DiscoverSailings(true)` 和摆渡牌 `DiscoverSailings(false)`，勿重复安装公共层、P89、P90、P108。接入演武时保留 `FerryHud` 的合奏提示，另接练习入口。镇景合流注意 `TownCanvas` 章饰、补遗、航灯、花灯和居民绘制顺序，以及 `ResidentStreet` 原脚点与节装独立回退。

## 离线验证

[check.py](check.py) 在同指纹 `build-pt5a_th1/Project` 与 `Project` 上分步运行，结果见 [checks.txt](checks.txt)，原始输出位于 `.agents/tmp/p4-game-v14/`。C# 9 非开发 NET_STANDARD_2_1 战役原源 299 份通过，仅 `M4Game` 原 3 条 CS0169；938 个资源 GUID 唯一。以下为合成档、托管键盘、绘制和声音调用记录，不是设备录制。

- `pass7/matrix/`：[12 局](routes.csv) 剑士/召唤师 × 铜叶/纸鸢先 × 守住/追回/开罩，8 局无夜航、4 局带合成首航，2,260 项断言。回放同 P84 逐字节一致。[补充检查](Festival.cs) 覆盖未读隐藏、公告只发现灯会、主动追踪、跨镇指路与预选、未接直接选行程、清场归档；此组夜航仅注册菜单行，实际夜航另验。举灯锁写期间重开两次、错局拒绝、解锁后同局重试和去重，另查选景锁写、取消、复读、换席、缺图回退、撤离无奖。
- [54 组镇景](layers.csv)：两职 × 普通/桥/钟 × 留门/灯下交班/满座 × 铜叶/纸鸢/关灯；核实际章饰帧、剧情灯、航灯和花灯覆盖，经济与原结局不变。巡灯前后分别走救援和三处补遗，保留 V11 裂墙精英入口。六居民各 24 帧检查脚点、相位、点击及头像；工坊、南门和南街阵可达。
- `first/masks/`：[两怪回放](masks.csv) 与 P47 一致。长按及停手不代点；同拍夺回、末拍追击、倒下重试、旧拍拒收、假身与伙伴命令、封罩正面拒绝及背侧收回通过。`pass2/audio/`：[583 行音效](events.csv) 统一 LF 后同 P84；12 声全触发，12 场各 4 种输出条件共 71,624 个状态和提示相符。
- `first/chorus/`：[626 行合奏回放](chorus.csv) 与 P108 一致，夜航两路首战、首领、重试与纪念、技能及手记互切、精英撤离；巡灯两个顺序保留基础招，合奏键不扣蓝不伤敌。未启用演武。
- `first/rollback/Project` 按增量退回 V13，1,769 件逐项相符。`first/v13-reader/` 和 `first/archive/` 分别编译 [Archive.cs](Archive.cs)：V13 生成两席 50 级档、三槽和 J 改键，剑士已首航、召唤师有待领请求；V14 锁写拒绝、解锁迁移、整树备份等值，待领可补、再开无重复。V13 独立读取器可重开完整迁前副本，拒读新版克隆，原件和保护副本字节未变。退版保留 V14 现场，V13 只用匹配的完整 `CampaignProfile.before-v14-<GUID>` 独立复制为 `CampaignProfile`，不用 `.partial`。

仅开发联编与离线复验。未开 Unity 或 Player，未验人物实机绘制、设备听感、真人、实体双机或发布。未写上游、根工程、单机包、真实档或 Git。本文件兼独占范围内阶段交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
