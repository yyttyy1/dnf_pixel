# 暮铃镇 · 城镇、交易与金币第六版合流

2026-12-28（上海），`D:/dnf`，基准 `master` / `9a42861f`。独占 `PolishJoin06/` 与 `.agents/tmp/polish-join06/`。旧工程、旧冻结和原成品只读，不使用真实存档，不执行巡检，不提交 Git。

第五版 `PolishJoin05/SHA256SUMS` 为 `da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15`，已重放核验 39 件。旧父本 `run-battle01` 仍为构建输入基底；仅在临时目录以普通文件复制项目，严禁联接回原稿。

| 稿件 | 范围 |
|---|---|
| PolishGold06 | 账本单位换算、首胜及回响收益、结算到上限保护 |
| PolishMoney06 | 角色、制作、交易、收据等金额显示 |
| PolishShop06 | 商店九格货架、买卖数量确认、礼包及冒险册弹窗隔离 |
| PolishAuction06 | 拍卖行商品浏览和点击后数量选择、寄售/撤单 |
| PolishPortal06 | 南门脚点进入触发、返回与取消防重复、移除交互提示 |
| PolishPortalArt06 | 仅贴地的浅青椭圆光圈，与触发区共用坐标和半径 |
| PolishTravel06 | 南门路线、关卡状态、首胜预览及南街阵确认页 |
| PolishResult06 | 通关奖励、金币、八格物品与战斗记录布局 |

`join.py` 以第五版同一初始源做三方合并，发生冲突即停，不覆盖其他组。`Adventure/CampaignHud.cs` 合并南门页与金额展示，原单选提示已移除；`Adventure/EchoCampaign.cs` 同时保留回响票据信息与实收金币。其余增量不重叠。以 Win64 Player 的 Roslyn 响应文件独立编译；正式 Unity 构建、实拍与游戏验证由相应组记录。

编译预演目录均在 `.agents/tmp/polish-join06/`。`preview-x65cmnp9/Project` 为交易四组；`preview-mt62jk9f/Project` 增加踩门和结算；`preview-ost2kvxt/Project` 为第一轮八组合流，已送实拍组，含极简贴地光圈。预演不是正式成品。

`preview-umbwt31h/Project` 在八组基础上叠加 `PolishZTown06`、`PolishZMarket06`、`PolishZFight06` 和 `PolishZSettings06`，只在按键设置中列出交互键。已核对十二组清单、101 件改稿、272 份 C# 与该预演源码一致。`SHA256SUMS` 摘要 `1305b09fc3d0442911b67a5546c67eb1e21867be7ffc388fa1aad491e7a8cf07` 用作按钮调整的父本。

`PolishButtonCore06` 管理共用按钮文字，`PolishButtonOther06` 管理专用按钮。合流工具重算并锁定前两层的完整清单 `button-base.sha256`，在同一父本之上合并第三层。总分支清单需含按钮组，不能沿用改稿之前的批准摘要。

`preview-4_55ky50/Project` 第三层合流成功。14 组、106 件，272 份 C# 编译无诊断；比对 `runtime.sha256`，仅 21 份按钮脚本变化。已交商城和 QA 组实拍。分支清单 `e8ea7e5b7f10ca64a939ff2146de22c300e386f16e95e4198893458d810553c2`，`SHA256SUMS` 为 `6ea22a628815f39460947f50e2bb2c7aa8f0a9ea57d5c7421a06c60da9b4464d`。新要求为额外语言留宽，该版只作下一层父本，暂不冻结。

第四层为 `PolishTextCore06`、`PolishTextTrade06`、`PolishTextFit06`。第三层实拍反馈：QA 组确认返回、出发、山道入口与回城按钮文字上下留白差 ≤1 px；商城组确认商店普通按钮、数量和禁用态正常，礼包整行文字仍偏下约 3 px，已反馈给 `PolishTextTrade06`。

`preview-11c7uwo8/Project` 第四层首轮合流成功，17 组 107 件，较第五版增量 77 件，较第三层更新 14 个脚本；272 份 C# 编译通过无诊断，先用 `PolishBuild06/campaign.py` 的 `inspect()` 只读预检该预演成功。`M4Game.cs` 保持旧稿；字体回退在 `CampaignHud.cs` 初始化样式时设置到既有字体对象。分支 `ada0ea42edaa4c7760c8ab383421ac849a43aa75add4b1eb03c1d430230ce888`，`SHA256SUMS` 为 `058471fb64ed291399de2017021c931dac85292c94a88461ad57444d0064e6d1`。已交三皮肤与多语言组，待实拍反馈。

`preview-2e62884j/Project` 按键行复调合流通过。17 组、107 件，272 份 C# 零诊断；589 件运行时清单对照 `preview-11c7uwo8` 仅 `Input/KeyBindingOverlay.cs` 有变化，37 像素按键行的文字再上移 1 px（不改变热区）。已读回分支摘要 `c1e35d2c910d522af9910d9e132153772bcba8e275ec33be96bc3527ab8c370b`，`SHA256SUMS` 为 `9db8f0db7711f36ca7c9028f810b970f046045a05f5dabae75fc30cd91aab326`，尚未冻结。

## 2026-12-28 上海 · 最终合流

`preview-e6j9jb0l` 修正德语分页页签占宽、双行按钮上下留白与随机礼包底行对齐。`freeze-igy_auj0` 复算 17 组 127 个输入，合流后 107 件，相对第五版增改 77 件。`overlay/` 已写入并读回。复核需保留原 `run-battle01` 父本，根目录执行：

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishJoin06/join.py check --approved 34e4115cd4b9c264cb71d9a15a8bb477b7575f2a9dfcbef63294f8aab69dcd06
```

- `SHA256SUMS` 摘要 `81c1741bdf4e3fe5b1f27568cc3ab88666a6d5e59639f413a78963a7d4844db7`，589 件运行时清单 `80c92553d6ba9aa22563f840356774993d16317e6fa731f2902235f206410ccf`，均与最终预演一致。含非运行时输入共 1,606 件。
- 272 份 C# 预编译退出 0，无诊断。`PolishBuild06/campaign.py` 的 `inspect` 及针对预编译 DLL 的 `report` 通过，核实 72 个字形、战斗提示、交易、南门和按钮文字调用。未用这些检查代替正式 Unity 出包。
- `.agents/tmp/polish-market06/mouse/probe-d14yt22i` 中文 51 项、`.agents/tmp/polish-textprobe06/paged-8d1h7rsd` 德法 24 项均退出 0，报告与冻结版运行时摘要一致。复核 42 件分页证据，卖材料与卖装备两种语言均在单行内，页签间隙、禁用翻页、切换及返回符合预期。隔离测试替换文案，非完整翻译。

token 用量或压缩阈值不可读取，无法精确判断 90%；统一阶段交接由总协调保存。
