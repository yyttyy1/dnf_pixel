# 暮铃镇 · 界面三案预览（剑士单机 Win64）

`D:/dnf`，`master`，2026-12-27 上海。按龙授权仅在 `.agents/tmp/p4-townbuild/` 新建独立工程。五景剑士比例修正版 `run-walk01` 作为唯一父本：`inputs.sha256` 摘要 `528de53f65196aecd46318cf73f6b0f2fa50f3e34e351ab2574b4df9f7cd5a84`，`raw.sha256` 摘要 `cd9acb9409789633d085efb58418549385c9259a6d6f034cb787879de3a32d56`。不改父本、根工程或旧包。

`run-town01` 已复制并核验 1,557 个源码及配置文件、6,443 个离线包文件（`pkgs.sha256` 摘要 `a4f67e8ff17a7c7940f5ab0819058b5f97aef6fb4d2d208e6921570a9bf5c4f1`）。保留 5,031 个 Unity 导入缓存文件，不复用 Bee、进程锁、旧包管理器与编译程序集。原十页、五景与剑士入口校验通过。新版《开始游戏》已在临时目录试生成，三款界面仅本次运行有效，城景偏好单独保存。

用 `python -B -X utf8 .agents/plans/p4/solo/TownBuild/town.py <动作> run-town01`。`prepare` 必须使用不存在的新 run；`cache` 可提前生成离线包归档。`build --approved <TownJoin/SHA256SUMS 的 SHA-256>` 仅接入清单锁定的城镇 C# 和新增元数据，用 Unity 2022.3.62f3 `BuildCampaign.Build` 构建。`verify --approved <同摘要>` 可复核构建及同版 `source.zip`（五目录及所有本地依赖，按 `Project/` 与同级 `pkgs/` 的相对结构解压）。

2026-12-27 23:23 上海：首轮构建 `run-town01` 已过。TownJoin 冻结清单 `9385d39df57bffd2739bffe5d34d8e9c510636e1c277216c0f52431edd80f6a0`，16 处替换 + 6 个新 C# 与对应元数据；`inputs.sha256` 1,569 件，`ac262ab1c8643957e11a52531e6504d98a86145b7690371eab424b0be4b63da5`。仅三案 UI，不含后续终局调整。`offline.log:1503` `Build Finished, Result: Success.`，退出 0。核验 47 份音频导入、十页五景、三案界面名、174 个 Texture2D，直接从游戏资源读回步行索引和六页 RGBA，与原版一致。DnfPixel.Campaign.dll 为 `8645e004…`，另两个游戏 DLL 去模块标识核对 IL 一致。

`source.zip` 117,332,729 字节，SHA-256 `5b5b3ca782edcdfba81baadec1ad77f33d6f357f17a0c67de768e9d3cd57d5bb`，8,018 件。`restore` 实解压至 `restore-l8ajkbkm`；1,569 输入和 6,443 包文件逐件一致，19 条依赖与本地包目录、锁文件相符；不重复启动 Unity。`raw.sha256` 137 件，`7ea1b442ff9a0834c46b711068aa3b5fd61451a741388673684005d511b50d0d`。

实拍组仅使用已锁定的 `Project/Builds/Campaign/` 和 `raw.sha256`，本组不启动 Player。必须在同版实拍、目视确认及龙通知后，才可 `publish --approved <同摘要> --qa <TownCapture 目录>` 走原版 P20 门禁及三个载体校验。已交实拍，尚未发布。

二轮 `run-town02` 由龙接手构建，冻结清单 `795a805ccebb4fd02402fce50e4b30187adea2e5ff831142d6186ad46b0c6b73`，同时接入已离线回归的回响入场修正。Unity Win64 构建退出 0；编入原十页五景，174 枚纹理尺寸无差异，步态索引和六页 RGBA 与父本一致。`raw.sha256` 摘要 `7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742`，已交实拍。

独立源码 ZIP 摘要 `d26b26b8623cf127e9a18c612e8b7f00224503b95c75e1f2b312446b18c0bfc4`，8,021 件。已实解压至 `restore-ogx9pcih`，源码 1,569 件、包文件 6,443 件和 19 条本地依赖读回一致。

2026-12-28 00:01 上海：龙目检通过，`town_ship` 仅执行 `publish run-town02`，无重构建。同版 D3D11 实拍 `town-6nhmljpq` 共 62 帧，证据摘要 `de56ec3d3bdefbd59303bdb6cfb1d509b078a3f65deee0aeabe3b6753db2868e`，原始 Player 对照 137 件一致（实拍隔离产品名除外）。[发布记录](proof/run-town02/release.json)及[校验结果](proof/run-town02/verification.json)已保存。

ZIP `Builds/暮铃镇-剑士单机版-20261228-000142-界面三案预览.zip`，102,772,099 字节，SHA-256 `083087b34eb60f3c0ff35c41dcfbe08c3f65e32cfcb9fb54e4de0b2665b27552`。ZIP、暂存目录 `pack-sgzjeg56` 和实际解压目录均通过 P20 140/140；直接运行同名目录的 `Player/Campaign.exe`。旧包保留。三款界面本次运行可切换，选稿台声音另行试听。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组只写独占范围，交接由龙汇总。
