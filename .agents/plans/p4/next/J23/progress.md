# J23 · v0.8 双职业首章候选 · 上海 2026-12-26

**终版已签出，交龙核验。** `D:/dnf/.agents/tmp/p4-j23/Project/` 是独立工程，父目录下 `candidate.sha256` 为唯一交付清单，五目录 1,994 文件，SHA-256 **`0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`**。战役等级上限 50，存档 v6；召唤师仅首章测试席，剑士保持全程入口。两位验证助手均已结束，实际核对其终版输入与结果后签出。初版 `f46f730f…d677dc` 已由本版替代，勿复用。`master@0ae590c`，未改根工程、J16、玩家档或共享记录，未提交，未启动 Unity 或 Player。

## 合入与复验

从项目根执行 `python -B -X utf8 .agents/plans/p4/next/J23/merge.py <步骤>`。当前锁版只用 `verify`（校验原件、回退、五目录、差分、资源及场景）或 `evidence`（再核双方证据）；**不在已锁工程重装**。全新独立工作区按 `prepare` → `wire` → `compile` → `lock`，再按 [Replay](Replay/progress.md) 与 [Checks](Checks/progress.md) 分别验证。需要原 J16、J07 Windows64 编译引用和对应上游包，Python 3.12+、Node、Git、.NET 8、Unity 2022.3.62f3 的离线编译组件。脚本限定本包临时目录；不运行编辑器、构建或游戏。

1. `T=.agents/tmp/p4-j23/`。只从 `.agents/tmp/p4-j16/Project/` 复制 `Assets Config Packages ProjectSettings Tools`。原件、独立副本、`T/source.sha256`、`T/rollback-j16.zip` 解包读回共 1,924 项一致。依次运行 G50、J20、J21、G08 的 `apply.py`，复制 J38 的 18 张 PNG，再应用 J57.patch 并复制两项资源。J21 的 `M4Game` 与 `CampaignHud` 保留 J20 开档与选角。按各包清单及合成中间指纹验收。
2. [J23.patch](J23.patch) 用工程相对路径，配合 [SummonTownMotion.cs](SummonTownMotion.cs) 放入 `Assets/Campaign/Runtime/Adventure/`。为 J21 新脚本、伙伴目录、J38 图集及 J23 脚本生成固定 GUID 与 `.meta`；P4 贴图使用 Point、Clamp、无 mipmap、无压缩、NPOT 不缩放。双导出后 JSON 和 C# 各自 `--verify` 通过。`export-config.mjs --check` 旧表通过。`T/content.json` 复核战役 31 件物品、14 配方、32 帧及旧表 20 帧；旧 M2 `Item.csv` 断门锋仍有原 `NO_SOURCE` 警告，战役另有对应配方，旧表完整来源检查不能记为通过。
3. `T/compile.rsp`、`T/compile.log`：用 Windows64 目标宏和引用离线联编 164 个战役 C# 源，0 错误；只有原 `M4Game` 的 `townBase/lampGateOn/lampsAllOn` 三项 CS0169。复核 626 个唯一 GUID、14 个场景绑定和 `Campaign.json` 引用。终版修改原件 49 项、新增 70 项、无删除。[119 项差分](changes.sha256) 与原件合并等于终版清单。`T/v1-to-v2.sha256` 记初版至终版 6 个文件：召唤战斗步态、图鉴两件、战败提示、名册和恢复页按键；已通知 J50 复用终版。

## 接口及边界

- `Progression/ChapterSession.cs:EnterChapter` 在 `chapterRooms.Start` 成功、`IsCurrent` 确认后、首拍前，仅召唤且已学 `summoner_basic` 时执行一次 `SummonGear.Attach(battle)`。重试走 J21 的新契约、独立装备观察者和入场构筑；剑士无召唤分支。J20 保留公共配置，席位按 `SummonGrowth.Project` 建目录；四杖按实际 `itemId` 取 J57 图标，缺图保留名称。
- `CharacterClassCatalog.FirstChapterOnly` 限制召唤师后章图和独立地区战斗入口；首章捷径补打、旧塔回访照常。`Campaign.StartSoloTrial`、`EchoLedger.Open` 和冒险册 `TestSeatLocked` 分别守住终局、回响和双人大厅。J25 适配完整旅程时再逐项解锁。召唤师名册、操作指南、图鉴和战败复盘使用本职业提示。未接 J50 前隐藏剑士衣橱、切换外观和剑技练习，保留独立召唤试炼。
- `WorldDriver.MoveWalker` 同时服务暮铃镇和山道前场；召唤师使用 `SummonTownMotion.Advance`，按 J38 原步距 × 7/16 推进，纵深 × 0.68，导航回调是唯一位移。走跑循环 700/240 ms，站街 6 秒，衔接 25 ms/格。同向减速从支撑姿势走 17 原像素，松键和反向允许立即中断，撞墙锁原方向，菜单冻结。`TownCanvas.DrawSummoner` 按 `motion.Page/Slot` 取契灵、持杖人物、光点三层，不镜像；`SummonArt.GroundFrame` 用战斗 120 Hz 时钟取支撑端点，右跑 0、左跑 4。J50/J52 拆层替换时勿将武器再画到持杖整图之上。

## 同版证据

- [六路结果](Replay/evidence/results.csv)：`p4-j23-replay/run-yw3laz3a` 以空合成档、物理按键替身驱动实际路由与模拟器，双职普通/桥/钟首跑 6/6，另进程 48,975 拍回放 6/6，五份原始 CSV 逐字节相同。各路 4/2/2 次主线首胜，Lv1→10、1,880 XP、9 项权益，合计 52 次重载。召唤三路实战均合击，双职钟路 Z 优先敲钟；六次败退重试无残留，装备账本均重建。旧塔重复通关不发奖，写锁下救援不误结算，解锁仅 +80 XP 一次，重进仍全街亮灯。剑士显示 C2；召唤 C2–4、试炼、回响拒绝。双人入口仅静态核对。
- [迁移与资源](Checks/checks.txt)：`p4-j23-checks/run-7styt0q2` 对 76,434 个累计 XP、179 组迁移边界、274 组非法状态、v0–5 主备共 12 份各三轮保存重读、旧权益及只读原件、双损恢复和名册写锁、双职业切换与非法装备技能、设置隔离均通过。J38 156 格分层还原，136 个城镇槽位和战斗 1,880 拍，J57 两职各 31 项 × 8 档及缺图、错图均通过。贴图为离线像素与替代接口验证；J38 走跑仍待选稿，Unity 导入、实机渲染、真人操作、完整召唤旅程与联机未验。
- 主包回读两边的终版 `source.sha256`、回放 `after.sha256`，均等于候选；实核回放 166 项输入、两次各 5 项输出、Checks 173 项编译输入及 11+9 项归档。初版结论未代替终版。

| 对象 | SHA-256 |
| --- | --- |
| J16 · `T/source.sha256` | `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60` |
| J16 · `T/rollback-j16.zip` | `6a0a3bf867017783c2fff16c17bb274901c4d706d73b0e75a13be43262447bea` |
| 六包 · `T/staged.sha256` | `b3a858c23f21c285afeecc1dad311761139f554a399479a4adb00be664fa4006` |
| `J23.patch` | `d209a14cd2b10e4adb5de112bd01d32226fd22173fb3cc1874b523b6b0debe2b` |
| `changes.sha256` | `18a6efef4d5918925049ae7f95ad095cc3aa1d9ee3265347ab3094b86ca53c0b` |
| `Campaign.json` | `0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096` |
| `CampaignTables.cs` | `fef2fe99704eec11c01cd0d8021d086b512cc5c8adb60f93ffd50d4f25f740f3` |
| `T/DnfPixel.Campaign.dll` · 离线联编 | `1fe354d58331cbe268099c71ed372d33a912087c549fe54cd5e9360b5ad1183a` |
| [八项交付清单](evidence.sha256) | `3734e99cc14665055d62e378dd9fe8af1981f2b463117adc0eefe9e26cc2e44b` |

回退：丢弃下游试验副本，从 J16 五目录或 `T/rollback-j16.zip` 解到新空目录，对照 `T/source.sha256` 逐项复核；旧版仅配升级前完整独立档、名册及旁档，禁止用 v5 覆写 v6 或把法杖档当剑士档。本次只动隔离工程，无真实数据需回退。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在本包留交接。
