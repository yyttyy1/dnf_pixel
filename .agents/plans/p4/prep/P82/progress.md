# P82 · 单人回响与终局三槽 · V12 预制

2026-12-26 上海，D:/dnf，master。本包与 `.agents/tmp/p4-prep-p82/` 独占。已交 P80 单人界面增量，正式接入和同版签收仍按 [V12-Join → V12](../../journey/future/links.csv)。未写正式工程、冻结候选或真实档，未提交。

## 接入

在未冻结的 `.agents/tmp/p4-prep-p*/…/Project` 工作副本先接 P78、P80，再运行 `python -B -X utf8 .agents/plans/p4/prep/P82/wire.py <Project路径>`，或调用 `run_path(str(PREP/'P82/wire.py'))['apply'](project)` 返回九个 `Path`。该差分校验依赖与唯一锚点，遇重复接入、旧 RaidFighter、路径重定向或源码冲突拒绝写入。P80 之外的网络接线归 P79/P81；请保留 `CampaignHud` 中的单人 `SoloTrialBar(181)`。原 P80 `db4641b2…d24f0` 不含 P82。回退丢弃工作副本，从该 P80 重取；本包不迁档、不改技能判定和奖励。

- [SoloAbilities.cs](Runtime/SoloAbilities.cs) 的 `SoloAbility.Preview(game,summit)`、`Echo(game,slot)` 和 `Trial(game)` 返回 `Id/Name/Use/Hint`，`Use` 为 `Empty/Echo/Core/Disabled`。门口预览读当前席的构筑，战中分别读 `Echo.Slots` 和 `Trial.EquippedSkills`，沿用 `FormSlot`、`GetSkillAvailability`、`SkillBook.Prompt` 与真实冷却，槽位不压缩。装配记录与按键分别读取，未绑定提示改键。
- [SoloAbilityHud.cs](Runtime/SoloAbilityHud.cs) 接 `QuayHud` 单人确认、`CampaignHud` 回响剑士与 J30 终局实际绘制分支、`SummonBar` 回响召唤、`TrialCueHud` 备用单人栏及 `HomecomingHud` 山门说明。保留终局的原队列、脚点与战斗画面绘制，仅替换 P78 开核状态条调用。双席仍走独立面板。
- 四地回响两职六招皆按原槽使用。招架需完美格挡，召唤标缺宠、有效目标、回收窗口、护垒与冷却。单人终局只认留痕开核时的挑星、远岫，原剑士选招和召唤师手令按原名明示禁用；不移槽、不换招。后续召唤试制未开放，`DisabledReason` 为扩展点。

## 复验与实际结果

根目录运行 `python -B -X utf8 .agents/plans/p4/prep/P82/check.py`。另加 `--compare .agents/tmp/p4-prep-p80/build-ad63cws_/Project` 可对比已组装输入，`--record` 仅在本包重录证据。只读 J30 清单 `ca5f03dd…fa765c`、P78 `f02288c7…a8e50` 与 P80 `db4641b2…d24f0`，取 P78 所需源、目录和配置重施 P80；逐项核对 P80 清单。最早副本 `build-yc3yvqz9` 缺远征战斗新剑招判定，已通知 P80，更正后才验证。

实跑 `run-dgezix08/Project`（含 `--compare`）。[输入指纹](inputs.sha256) · [九项差分](changes.sha256) · [结果](results.txt) · [逐槽回放](matrix.csv) · [界面文字](hud.txt) · [证据](evidence.sha256) SHA-256 `74c90848f0f8b12e34bd168792bd8a904e9d00b96cc0a6894b6cdefaae8a6c51`。

1. J56 离线 Windows 开发条件编译 247 份 Campaign 源和 G08 .NET 8 / C# 9 合成档驱动通过，各有三条已有 M4Game 未用字段警告。冲突锚点、重复安装均拒绝，源哈希保持。
2. 双职各 229 种布局，回响和终局各预览一遍，共 916 次；改键 F/G 互换、H→K，核原 ID、空槽、使用限制、未绑定提示和角色档只读。原配及混合三槽共四组各验八种同时按键、开核错槽拒绝、用基础招式通六段。
3. 双职各六招 × 三槽：36 组回响分布四门，每组实扣一次、失败后从满蓝和零冷却重放同招。验证缺宠不扣、折返二按不重复收费、踏垒计时；招架先拒绝，再由测试夹具在完美格挡帧输入一次正面受击，经真实受击与收招判定开窗。另 36 组单人终局均实际失败、重试、完成六段。两剑招逐槽开核分别第 12/23 拍命中，30 组禁用无替代，未确认结局不写盘。

界面用原方法加记录画布检查文本和基础矩形，非 Unity 截图。回响专项验招与恢复，未覆盖各地首领通关；未验 Unity/Player、真机字体与操作、组队联测或发布。token 用量或压缩阈值不可读取，无法精确判断 90%；此处为分包交接。
