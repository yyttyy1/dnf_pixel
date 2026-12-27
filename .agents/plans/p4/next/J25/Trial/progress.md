# J25 · 单人抹平者六阶段 · 2026-12-26 上海

双职业 Lv.50 同版联编与规则回放通过。`D:/dnf master@0ae590c`，独占 `J25/Trial/` 与 `.agents/tmp/p4-j25-trial/`。J23 原件、J25 合流工程仅作输入；未动根工程、真实档、联机、四章表与旧道场，无提交。

## 接入

从 J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 五目录 1,994 项复制并逐个验签。在**新副本**按工程相对路径 `git apply trial.patch`；位于父 Git 工作区内时按 [Checks/run.py](Checks/run.py) 设置 `GIT_CEILING_DIRECTORIES`。补丁 `429c37759547f673a76eacb74be8d193aac4de8751cfcade967c72101e974528`，改 7 件，新增 `SoloTrial/TrialCaster.cs` 及 `.meta`。不要编入 Checks。当前 J25 锁版已经包含，勿重复应用。

- J25 主包负责解除测试席和山门限制、`Campaign.Command` 与 `CampaignControls.Frame` 路由：试炼召唤保留真实按下沿、`Held`、护阵、跳跃、借风、瞬移方向；`CampaignControls.Flush` 调 `game.Trial.ClearPendingInput()`。本包 `M4Game.OnApplicationFocus` 失焦调用 `game?.Trial.SuspendSummons()`。清蓄按与失焦解约分开，后者不退蓝或重置已付冷却。
- `TrialGate.Caster` 仅对当前召唤师试炼返回独立 `BattleSimulation`，`game.Battle` 仍为空。`TrialRoom` 保留原时钟、门槛、基础数值同步和剑士 `TrialPlayer`。召唤使用 `SummonGear.Attach`、真实手令及装备账本。每拍只映射当前一个靶，开窗且本人脚点在目标 ±32 纵深内才可命中。双拍与双镜只认手击；倒流只认主人截令的真实打断，25 蓝；留痕按靶实际生命差额归算，合击收据不叠加。失败、胜利、撤回均解除契约并清靶；重试新建仿真与装备观察者。两职业均禁额外槽，原装配留档。
- `HomecomingHud` 山门说明、`TrialCues` 阶段/失败提示、`TrialCueHud` 伙伴与冷却栏、`FinaleStage` 角色渲染均按职业取值。召唤试炼复用 `SummonArt`，专用栏只读当前试炼，避免访问章节对象的 F/G/H。原 `TrialEnding` 保持首胜显式确认与重读规则。

## 同版证据与边界

工程根执行 `python -B -X utf8 .agents/plans/p4/next/J25/Trial/Checks/run.py --source .agents/tmp/p4-j25/Project`。J25 清单 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`，复制并核对实际消费的源码及配置；`run-x36jxyqp` 联编 166 项 C# 9，只有 M4Game 既有三项 CS0169；DLL `719bad9f4c610d44a1885701b458608d77cbe16d4ecb5ff26fdbe1611f27c000`。省略 `--source` 为 J23 + 本补丁独立检查，`run-1yse55k2` 联编 165 项后，仅测试副本替换 `FirstChapterOnly` 返回值并调用 `SummonControls.Read`。合流检查走真实 `CampaignControls` 及选角门槛。剑士用 M4 逐拍命令，召唤用物理按键替身，瞬移/借风和伪造槽由命令直测。两环境各跑两次，四份 [结果](Checks/result.csv) 字节相同，SHA `80dd4bbbaa42d3d77d0c14b43c8dd4daf75cc1243c01ac086425b8d7a1e3444f`，见[交付清单](evidence.sha256)。

- 两职四个入场条件逐项缺失均拦截，合成前置主线按必要权益累计到 50 级，真实山门战斗首胜/再战：剑士 2,111/2,072 拍，召唤 1,013/1,126 拍。基础装备剑士再战用追斩、正面格挡回蓝。召唤手击、护阵回蓝，铃鸮截令 100→77；单宠长按 36 拍只扣 45 到 32，保留截令 CD，随后撤回；三宠合击仅前两击结算至 0；追令 77→50，冷却内重复无效。提前发令、伙伴代印、跨线截令、35 拍取消、失焦、失败重试、撤回复查均通过。
- 双职确认前不写盘，连续两次锁写保留同一凭据；解除后仅多 `ending:ENDGAME_TRIAL`，重载《留门》成功，持锁再战不发新凭据且主备原文不变。未重跑 J15 另外两条补遗尾页，未从首章重玩。无 Unity/Player、实机画面或真人听感验证；合流之外的装备构筑、全旅程由 G09/J25 Replay 负责。

回退：新建干净 J23 副本重新按需合流；单撤时先去掉主包 `Trial.ClearPendingInput()` 依赖并恢复测试席限制，再逆用补丁。没有新增存档结构。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界在本页交接。
