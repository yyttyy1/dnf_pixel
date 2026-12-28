# 双职业单机 Win64 · 构建预检和放行入口

2026-12-28 上海，`D:/dnf`。**仅已验证未移植三案的双职基线及离线拒绝条件，未运行 Unity、Player、制作或发布 Windows 包。** 旧剑士预览包保留。脚本故意拒绝把本次基线拿来直接出包。

输入 [EchoJoin / Solo](../../game/EchoJoin/Solo/candidate.sha256) `986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4`，`.agents/tmp/p4-game-echojoin/merge-w5n0bz4i/Solo/Project` 2,065 件全部相符。独占工作目录 `.agents/tmp/p4-twinbuild/run-3ihpn4b5/`，以 `qa-pylx5f9p` 的 [preflight.json](proof/preflight.json) `f4cdb4d1a5e903408d04356aab5d58bbb2f229810975e9605e5697adea32dab2` 为准。早期未完成目录不用作证据。

- [201 件构建改动](proof/delta.sha256)仅在副本：199 个 `Assets/Resources/P4/*.png.meta` 将 `textureShape: 2` 改为 `1`，另改 [manifest](proof/offline-manifest.json) 与锁表。19 条依赖均为内置 14 包或本机相对路径 5 包，核过 J07 缓存的 6,443 件 `a4f67e8f…`、版本和依赖图。离线锁表按 Unity 的本地 `package.json` 顺序序列化，摘要 `ab4416d1…`。最终输入清单 `ec3d51cd1f1d2e6548ead9465f38afd51949f715c0c3f9785df637f51569bb0d`。已按 `before/` 恢复独立 `rollback/Project` 和另一个 `restore-yd99vyzx/Project`，均与 2,065 项原始清单一致。
- 4 组托管编译 436 源，0 错误、原有 4 条 CS0169。唯一场景 `Assets/Scenes/Campaign.unity`，入口 `BuildCampaign.Build` / StandaloneWindows64 / BuildOptions.None。`DuskBell / TwinJourney15`、独立 GUID 及应用标识。单机保留共享类型，关闭建房、加入、联机寄售、大厅和双影路线，不声称删除全部网络代码。未打开护石、GM 或实验室。
- [名册与菜单](proof/menu/run.txt)：合成目录内，默认剑士、F2 名册、新建召唤、两职重开、改键、旧档哨兵及联机拒绝通过；双职各 274 项。 [终局](proof/finale/run.txt)：每职 229 套 × 两入口、回响和试炼各 18 次重试；矩阵和 HUD 与禁用态基线相同。名册绘制、真人操作、独立进程重开仍待实机。
- 404 项 Resources 逐件建表（`qa-pylx5f9p/resources.json`，`8d37748f…`）：199 张 PNG、116 条 WAV、89 项 TextAsset，含 56 张二进制 PNG、五景、7 套角色图集 27 页、21,928 格与 7 套衣装。WAV 比对 48 kHz、声道、帧数、字节长度及编辑器导入调用，非选稿台新增音效。
- [拒绝验证](proof/gates.json) `audit-ca54tm5n`：116 条模拟导入日志通过，11 类异常拒绝，含缺项、重复、错采样率、错帧数、旧 47 项清单、缺图、改联机/身份/回响/编辑器以及未合流原版。三份双职说明通过 P20 文档检查。**模拟日志不能代替实际导入。**

## 离线复跑

Python 3.12+、Pillow、Win15Ready / Win15Walk 原有 J07、J16、.NET 8 和本机 2022.3.62f3 托管引用。由仓库根目录执行，每次使用独立输出。不调用编辑器、Player、Git 或巡检。

```powershell
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/twin.py
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/twin.py --check run-3ihpn4b5
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/check.py run-3ihpn4b5 qa-pylx5f9p
python -B -X utf8 .agents/plans/p4/solo/TwinBuild/twin.py --undo run-3ihpn4b5
```

首行新建基线，后三行分别是重验、拒绝测试、从既有副本恢复到新目录。`--undo` 不覆盖任何现有目录，不接触存档。恢复保留原候选三案（如有），要退回未移植版则选原始 EchoJoin。旧剑士包与 `SwordJourney` 存档原样保留，切换时先退出当前游戏，不跨产品搬档。

## 合流后另行授权的步骤

1. 用 `twin.py --source <含Project和candidate.sha256的私有单机层> --pin <龙确认的新清单摘要>`。仅允许 [TownJoin 二稿](../TownJoin/SHA256SUMS) 的路径集合及相同的 6 对新增源文件和元数据，不能直接套剑士稿。若新增移植专用文件、引导文案换位置或正式开关变化，先复查代码和检测项，不能抹去条件。原菜单绘制替身不具备三案绘制能力，合流分支会复测真实名册逻辑、联编、源入口及终局；需由合流组和同版实机补足界面重测。记录新 `run-*`、`qa-*`、`preflight.json` 的 SHA-256。对新目录执行 `check.py`。
2. 仅当龙批准该合流清单及预检摘要后，执行 `python -B -X utf8 .agents/plans/p4/solo/TwinBuild/ship.py build <run-名> <qa-名> --pin <新候选摘要> --approved <新预检摘要>`。这是唯一启动 Unity 的动作，使用新副本、相对离线包及原 Player/run.py 的后台参数和离线环境。`verify` 替换 `build` 可重验。须确认独立进程退出 0，验证编译后五目录、资源名/类型、逐条 AudioClip、纹理尺寸及流、角色页原始 RGBA、TextAsset 字节、产品名和 DLL。未实测的序列化字段以真实 Unity 2022.3.62f3 输出复核，差异一律停下排查。`validated.json` 与 `raw.sha256` 都有效后再交实拍；本脚本不启动 Player。
3. 实拍组单独复制同版，`Player/` 仅替换 `Campaign_Data/{app.info,globalgamemanagers}` 中等长 `TwinJourney15` → `QA` 加 11 位小写十六进制字符，私有身份。实拍目录 `native.json` 必有 `raw`、`candidate`、`dll`（取 `validated.json`）、`identity`、`reviewed:true`、`files`（证据相对路径 → SHA-256）、`runs`（至少两职 `swordsman` / `summoner` 各 `first` / `reopen`，每项字段为 `class,stage,log,exit`，独立日志退出 0）、`checks`（每项 `pass:true`、非空 `evidence` 路径数组）。必验键见 [ship.py](ship.py) 的 `native_gate`，包括两职重开、终局、活动、存档隔离、闭网、十页五景、名册与三案。名册和三案均须不同 PNG。原始证据及目检完成后才可锁该报告；脚本检查摘要和结构，不能代替目检。
4. `publish` 替换第 2 步的 `build`，追加 `--native <实拍目录> --reviewed <龙确认的native.json摘要>`。先核 Player 同一性及实拍，再将原始 Player 与三份双职说明进行 P20 清点、独立 ZIP、暂存及实解压回读。均过后方可建立新 `Builds/暮铃镇-双职单机版-时间-界面三案预览`；二次核文件和 ZIP；校验记录在该 `run-*/pack-*/verification.json`。失败不复用残缺目录。上述第 2–4 步均待执行，当前无新包。

本页兼本组交接；token 用量或压缩阈值不可读取，无法精确判断 90%。
