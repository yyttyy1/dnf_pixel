# 暮铃镇 · 剑士画面精修（Win64）

2026-12-28 上海，`D:/dnf`。只读父本 `.agents/tmp/p4-battlebuild/run-battle01/Project`。父本 `inputs.sha256` 摘要 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f`，`raw.sha256` 摘要 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`。

隔离副本 `.agents/tmp/polish-build/run-polish01`，1,583 项工程输入逐件核验通过，19 项依赖共 6,443 件；私有导入缓存 5,057 件。先按相同的目录结构检验 `.agents/tmp/polish-join/preview-6_tw11eg`，再向构建副本接入正式冻结的 PolishJoin 清单 28 项，1,592 项最终工程输入，`inputs.sha256` 摘要 `6fa54d8b984fd4ec91b15b8563e149eb79c73eabca5e2cec35049f84621750ab`。`M4Game.cs` 仅增加销毁数字图集的调用。说明文件已同步南门和冒险册改版。

2026-12-28 获龙确认冻结摘要后执行下列构建命令。脚本从未执行 Player；实拍使用单独的测试身份和测试档。只有 `validated.json` 生成才表示 Win64 构建、资源与程序集通过核验；复原源码后还需要 `restored.json`。本地试玩包需要验收通过的同版实拍路径。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishBuild/polish.py build run-polish01 --approved eb00110cd11a6d6c193867e0641eaa0b1ac18f0db85215832bdf056f22efcc57
```

构建通过并回读 `validated.json`，原始 Win64 `raw.sha256` 摘要 `6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007`。主 DLL 摘要 `4edb79c5ddfd3361d6cca071a2c551c02483d19b77b51ffaf7c4a9274b9fa62d`，`ArtDigits.Draw` 与 `ArtDigits.Dispose` 各一处 IL 调用。Unity 日志中 `Hidden/DuskTown/CombatSilhouette` 顶点及片元各保留两种变体，D3D11 共四个唯一程序。包内 `combatsilhouette` 索引 175、类型 48、程序 1,711 字节。十页、五景、174 纹理和六张城镇 RGBA 验证通过。已将采集路径发给龙。

`restore run-polish01` 实解压 `source.zip` 共 8,041 件，文件摘要 `336e0a816c11c3b3313aea216607b20702447bd8df11e2975fd32d79ef6db178`。`restore-mzg9g_ul/` 工程输入、19 包依赖均已核对，见 `restored.json`。等待同版本实拍验收和龙确认，再执行 `publish run-polish01 --approved <同冻结摘要> --qa <polish-film/take-...路径>`。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组仅写独占目录，项目交接由龙统一汇总。
