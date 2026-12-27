# P60 · 契灵换阵手令 / 2026-12-26 上海

交龙、P40 与 V12-Book。**隔离预制完成**。[双招慢放](motion.gif) · [手令、火狐、矿甲犰与护垒](contact.png) · [六肤 × 四杖及卸下](six-tones.png)。GIF 是图集按动作分镜合成的 ⅓ 速演示，折返在第 64 拍二按、护垒在第 112 拍挡击，不是实机录屏。

`D:/dnf`，`master@0ae590c`，共享工作区已有未提交改动。仅在 `.agents/plans/p4/prep/P60` 与 `.agents/tmp/p4-prep-p60` 交付，未改根工程、上游和共享记录，无提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按并行独占约定以本页交接。

## 接线

先 P38 隔离副本 → P39 → P40 → 本包 [wire.py](wire.py) 的 `apply(project)`，再接桩阵等包。须有 `Assets/Campaign/Runtime/`、`Assets/Resources/P4/j52/summoner/` 及开发版的 `P4/j56/lab/summoner/index.json`。例：`python -B -X utf8 .agents/plans/p4/prep/P60/wire.py .agents/tmp/p4-v12-join/Project`。只接受 .agents/tmp 下未冻结的独立副本，重复安装拒绝。回退弃用副本，从前置重建；无存档或配置迁移。开发副本 [17 项差分](delta.sha256)。

- `Combat/SummonBattle.cs` 入场时在 `RememberSummonPose` 之后订阅 `OrderSignal`，读 P39 的 `Orders` 与 `OrderEvent`。[OrderVisual.cs](Runtime/OrderVisual.cs) 按局、宠物实例与拍号过滤；同一折返逐敌事件只取一次，回程当拍落在二按脚点，原落点到新脚点绘 12 拍独立尾迹。无二按只归队。护垒和 96×64 地面角标锁定施放朝向，挡击同拍移除保护区，碎片最多 16 拍；换房、重试或失宠不残留。火狐待收或矿甲犰出击时覆盖原跟随层，不叠两只。靠近主人时移到身后，保留手指轮廓。
- `Features/j52/SummonPose.cs`、`SignalTable.cs`、`Adventure/SummonArt.cs` 追加折返放 / 收 / 踏垒，60 / 30 / 60 拍。受击、瞬移、跳跃、倒地优先。J52 追加 `page6.png`，原生左右 `action[376..431]`、八相 `stride[2048..2495]`；读取既有 `WornAppearance`，开发镜另增六条时间轴，玩家镜未加战斗动作。32 PPU、脚点 (128,180)；[人物页](art/page0.png) / [图集索引与锚点](art/index.json)。
- `P4/p60/`：[火狐](art/ember.png)、[矿甲犰](art/stone.png) 各 16 格，64×64、脚点 (32,56)、64/3 PPU；[护垒与回程尾迹](art/wall.png) 20 格，128×128、脚点 (64,88)、32 PPU。[槽与拍数](art/orders.json)。图层与判定分离，契灵缺图回落原跟随帧。正式合流沿 `journey/future/links.csv`，预制不替代 V12 同版签收。

## 复验

源稿与风格见 [DECISIONS.md](DECISIONS.md)，复用项目原创 P11/C3、J38/J48、J55、P03 角色与伙伴笔触；两手令、二按拢指、两宠关键帧和铜鳞垒为本包新作。需重绘时在工程根依次跑 `python -B .agents/plans/p4/prep/P60/source/hands.py`、`python -B .agents/plans/p4/prep/P60/source/companions.py`、`node .agents/plans/p4/prep/P60/source/barrier.mjs`。透明图集随包提供；只做联测无需重绘。

`python -B -X utf8 .agents/plans/p4/prep/P60/check.py`，Python 3.13 / Pillow 13 / 微软雅黑 / .NET 8，复用 G08 的 C# 9 离线编译入口和本机托管引用。J26 清单 `e5583e76…7f00e`；P38 清单 `7353162b…2b83b`；逐项核实所用源与图页，[输入指纹](inputs.sha256) · [证据清单](evidence.sha256) SHA-256 `3dfdeed690ad36dd7de8583ee29743b1edc7e9437a006a8c06d075c63591d60c`。

实际运行 `.agents/tmp/p4-prep-p60/orders-ljs8rs2x/Project`。联编通过，仅原 M4Game 三条 CS0169。[C# 980 项断言](checks.txt)：原战斗 Tick，两向 18+120 / 24+144、提前二按、命中与挥空斜线、挡击、失焦、受击、双令并存、换宠/退房/重试、176 拍两次取样对照不取样的 HP、MP、CD、目标血量和事件序列。[回填实测](pixels.json)：1,288 份 RGBA 图层、448 组鞋步、1,344 处六肤掌盖杖，握点偏差 0 px，四杖最少可见 198 / 253 / 275 / 315 px。实图检查后修了回程/跨身遮手、护垒三列间距与碎片轨迹。尚未启动 Unity / Player；实际 GPU 缩放、双机同屏遮挡、真人手感、发布和可选 Mod 扩展帧兼容待对应合流复验。
