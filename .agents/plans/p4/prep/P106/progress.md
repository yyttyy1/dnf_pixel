# P106 · 护石工坊隔离交互 · 2026-12-26 上海

D:/dnf，master@0ae590c。仅在 `P106/` 和 `.agents/tmp/p4-prep-p106/` 交付。J30 工作副本已实接暂停菜单和三槽交互，正式入口、授权、掉落均关闭。未改根项目或上游，未提交。

[配装](swordsman.png) · [换砂确认](swordsman-offer.png) · [进本锁定与恢复](summoner-room.png) · [操作轨迹](trace.tsv) · [输入指纹](inputs.sha256)

## 复验与接线

根目录执行 `python -B -X utf8 .agents/plans/p4/prep/P106/run.py --project .agents/tmp/p4-j30/Project`。需本机 Python/Pillow、微软雅黑、.NET 8、J30 compile.rsp 所用 Windows64 引用与 C# 9 编译器。`--project` 只读，默认同一 J30。`--record` 仅审核变更后更新本包证据。脚本比对 J30 清单 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`、编译选项、逐个源码及上游指纹，额外源码、漂移、重复接线或锚点冲突均停止。每次在私有 `check-*/Project` 生成最小 Campaign 源副本，供复看，不可当完整工程打开。

- [run.py](run.py) 的 `patch` 仅在 `Adventure/SettingsHud.cs` 的 `PauseHud` 和 `PreferencesFrame` 加两个条件入口；`stage` 将本包及 P54 Conversion、P71、P102、P103、P104 置于 `Features/P106/`，统一包裹 `DEVELOPMENT_BUILD && P106_STONE_SAMPLES`。P104 的 C# 9 record 在 J30 仅由本适配提供一次 IsExternalInit 标记。后续合流若已有依赖或标记须复用，勿重贴。
- [StoneHud.cs](Runtime/StoneHud.cs) 接现有 `MenuKeys`、`NavHelp`、`Fence`、IMGUI。单机城镇暂停后可点击「护石工坊 · 样品」或从第一行上移确认；改键随菜单。确认页返回先取消，再返回暂停菜单。队伍、实战、待结算、危险确认等不开放。关闭页面即销毁两份内存样品。
- [StoneWorkshop.cs](Runtime/StoneWorkshop.cs) 管控键鼠共用按钮、翻页、换职、战斗演练与手动时间。选一枚再点甲/乙的槽装入或替换；卸下模式点槽移除。选库存后换砂或点定向目标，核对实例序号与余额再确认。两套同时锁定，模拟出招后一秒收招，切预设再推进一秒、重连，保留 29 秒余量。离房恢复镇内原配置。
- [StonePanel.cs](Runtime/StonePanel.cs) 绑定同一 P102 `StoneStore` 和 P103 `StoneExchange`，`samples` 默认 false；P71 只提供宽度、演练规范和 `InspectWave`；P102 处理存取和引用，P103 处理报价和原子确认，P104 `BattleLock` 处理局内切换。只传样品实例，无正式角色、材料或技能修改。第四种样品可填槽，双向转换由 P103 拒绝。

## 离线实测与边界

取证 `check-a6vj33lo`，锁定指纹再跑 `check-uu7wlhox`。输入清单 SHA-256 `20188906b55b15a15756901ef8818cf9ccf8907aace0be760c282d5c5bbf4975`，轨迹 `3394bb03d429f9a1dc5241f3f30e28c2232ed1db3aa74b17fc422df754118871`。

1. 227 份源码在无符号、仅开发、仅测试、开发加测试四种 Windows64 条件下离线编译通过。前三份 DLL 不含工坊入口和样品模块，第四份具备；仅原 M4Game 三处闲置地图字段 CS0169。
2. [Check.cs](Check.cs) 以录制宿主运行真实 StoneHud partial 和独立交互层，214 条断言、173 步记录。覆盖双职两套三槽复用、同纹异件、同件重复、刃风等级/学习/装配/提案、无段召唤、换角、旧材料/异池、穿戴/备用引用、取消优先、库存翻页、过期预览、锁定后确认、同报价写锁重试、重复确认和重新开档。另验动作中拒切、30 秒切换、重连 29 秒与原镇内档保留。合成持久档仅在测试目录。未重验 P102 迁档全矩阵、P104 战斗归属和命中细节。
3. 六张离屏布局按同一批 UI 指令检查 1280×720 边界、重叠和文字宽度，选三张已查看。图为离屏测量示意；无 Unity、Player、真实键鼠、双机、真人或发布验收。未接 v1.5 累计版或 D1-Check。正式 J37 仍须 V15 同版复验 J36/G13 并通过 D1-Check。

回退移除测试符号即可剔除入口和样品模块，或丢弃个人源副本重新从只读 J30 生成。token 用量或压缩阈值不可读取，无法精确判断 90%；本文为独占区阶段交接。
