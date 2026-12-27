# V20Workshop · 单人护石工坊隔离增量

2026-12-27 上海，`D:/dnf`，`master@f185b3aa`（读数）。双职在 V15 Fix 合成名册上的三槽配装、转换、锁定和战中切换已接入单人暂停菜单。**开发样品，正式开关关闭**。没有奖励、技能改段、掉落、联网或正式档版本变更。J35、J36/G13、D1-Check 未验收，不签 J37。

[剑士配装](sword.png) · [召唤师配装](summon.png) · [换砂确认](sale.png) · [进本锁定](switch.png) · [离线轨迹](trace.tsv) · [编译组合](builds.txt)。图取实际菜单指令作离屏排版，已检查 1280×720 边界、重叠、字宽；非引擎截图。

## 复跑和接收

在根目录运行 `python -B -X utf8 .agents/plans/p4/game/V20Workshop/verify.py`。Windows，Python 3、Pillow、微软雅黑、.NET 8 SDK、V14 的 Windows64 引用。`--record` 仅维护者核对变化后刷新本包证据。[assemble.py](assemble.py) 只生成干净的 Fix 增量副本；[verify.py](verify.py) 另跑四组编译、合成重放、原版与修订版的应用和逆向恢复。每次在 `.agents/tmp/p4-game-v20workshop/run-*/` 新建；本次 `run-uw0xbdf5`。每个父本须位于 `.agents/tmp/p4-game-v15/` 或其 `Fix/`，含 `candidate.sha256`、`Project/`。

| 基线 | 父清单 SHA-256 | 应用后清单 SHA-256 |
| --- | --- | --- |
| V15 | `c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3` | `c91fce40c474570ceb44914a26621aff1c103c61ca07f710b3139d446f3d9d78` |
| V15 Fix，联编及重放用 | `b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253` | `c1ec60038afd1cb8e9457cd8b305f337df27deea3cb3aea08b1c9075d0b2f1bb` |

两父本均实测 1,915 件 → 应用后 1,940 件（含 `.meta` GUID 排重）→ 新副本恢复 1,915 件，逐件字节与父清单一致。原始两棵目录末检不变。副本分别在 `run-uw0xbdf5/{Original,Fix}/Project`，恢复件在同级 `rollback/Project`。

[22 项输入](inputs.sha256) `22041f548c0827dd3a55fde1614240c926fa3c185b6b8c391845ea8d867b6b3d`，文本按 LF；[29 项增量](delta.sha256) `cc9909f609b975c2509a59bb20a9e082afc748cd536f2bbf3749c55e5a5e1d8d`，[覆盖包](overlay.zip) `2c0b28c3896a86d4ce5c60576f7d02d888ff08c2584be62776fd073c8b1e22a7`。仅在对应父本新副本应用，其他候选由指定合流人按[四处公共文件差分](hooks.patch)重对，勿覆盖分支修改。`MirrorPairEntry.cs` 沿父本。新增 `Features/StoneSamples/` 内 12 份脚本及 13 份元数据。P54 Conversion、P71、P102–104 沿用原包，P106 只留配装、翻页、导航、确认；合流若已有这些类型或 `IsExternalInit`，共用一套并重核符号。撤销时从相应父本还原四个文件并省去新增项，独立 `Synthetic/` 不迁入角色目录。

## 调试路径和证据

- `DEVELOPMENT_BUILD && V20_WORKSHOP_SAMPLES` 才编入整套逻辑。`M4Game.Awake` 双符号分支只认 `DNF_V20_WORKSHOP_SANDBOX` 指向本次运行下带标识的 `Synthetic` 绝对路径，缺失报错，不回退到玩家档。`Synthetic/User/CampaignProfile` 来自 P89 V15，`Synthetic/Samples` 单存 P102 样品。读角色 ID、职业与既有 `expedition.id`；无稳定身份时关闭该席，不补造身份。换角用城镇名册原有选人、重载、销毁流程。[WorkshopSession](Runtime/WorkshopSession.cs) 持有库存，关页只丢弃视图。
- 暮铃镇暂停点「护石工坊 · 样品」，或第一行向上后用当前确认键；[WorkshopHud](Runtime/WorkshopHud.cs) 共用 `MenuKeys`、`Fence`。选择库存点槽替换，卸下模式移除；换砂及定向兑换先预览，返回先取消。进单人本后「切换护石 · 样品」只允许收招后免费切换。`NewRound` 冻结甲乙两套；`Campaign.Tick` 每个有效 120 Hz 规则拍推进一次，暂停不推进；败退重试保持文件锁并从原配装开新轮，回镇释放锁。关闭样品功能只需去掉任一符号。
- C# 9、Windows64、332 份运行源码四种组合编译；无符号、单开发、单样品的 DLL 均无工坊类型，双符号包含。仅父本 `M4Game` 三处 CS0169。[Probe.cs](Probe.cs) 用同源码加录制宿主，替换物理按键边沿及画图，复用原 `PauseHud`、`PreferencesFrame`、`InputRouter`、工坊、战役、名册。双职 323 条断言，第二进程逆序重开 42 条。轨迹 SHA-256 `f4a958b13d64888ac8c108fa482f8402bd2e3bb80b2dc9205d50fdc98a618d0f`。
- 两个 Lv50 v6 旧档从两组三空槽、零库存/砂/进度/凭据开始。仅夹具调用一次 `SeedSamples(0)`。改键 J、点击、确认取消；同件重复、同技能、当前与备用引用、异职、旧报价、写锁保留原报价、重复确认均验。每人五件、四件占六槽、换砂和兑换各一笔，冷启重读一致。除主动选角的名册主备外，其余合成档文件前后字节相同。
- 两职均通过真实 `Campaign.EnterEcho(0)`、战败重试、离房、`StartSoloTrial` 和再撤退。另一个句柄不能写六格、切换或再入场。剑士破势第 73 拍、召唤手击第 41 拍可切，动作中拒切；切换前后生命、蓝量、技能冷却、召唤归属与契约值保持。暂停反复开页余 3600 拍，经过 3599 拍拒切，满 3600 拍可切；重试不释放两套，返镇恢复入场预设。未重测 P104 模拟命中历史，不推定正式授权或重连正确。

未运行 Unity、Player、双机、真人及发布流程；支线渡口、组队、换图及结算不开放此入口。只写本包和独占临时区，未写 Git。token 用量或压缩阈值不可读取，无法精确判断 90%；本页为独占区阶段交接。
