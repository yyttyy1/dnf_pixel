# 暮铃镇 · 暮铃集市 Win64

2026-12-28，上海。第六版独占目录 `PolishBuild06/`、`.agents/tmp/polish-build/run-polish06/` 和最终 `Builds/` 新目录。旧版只读；测试使用独立身份及合成档，构建脚本自身不运行玩家程序。

`campaign.py` 复用 `PolishBuild05` 的离线依赖与构建工具；沿用 `run-battle01` 输入 `36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f` 和原包 `39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732`，从只读预备目录 `run-polish03` 复制独立本机缓存。已核验初始工程 1,583 项和 19 个离线包 6,443 件。`warm` 使用独立 Unity 2022.3.62f3 进程只预编译工程依赖，退出后检查初始源文件未变。

第五版差异基线 `da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15`。第六版接入要求保留第五版全部文件，仅增改 `Assets/Campaign/Runtime/`，复核合流 `delta.sha256`，保留原有入口、遮挡 shader、地图纹理、三套战斗主题、六种伤害字形及步进、连击和预警的程序集核验，并追加传送门、传送页、奖励区、新商铺、拍卖数量弹窗和金币格式调用核验。指南同步新南门、交易和每包 2,000 金币操作。

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishBuild06/campaign.py prepare run-polish06
python -B -X utf8 .agents/plans/p4/solo/PolishBuild06/campaign.py warm run-polish06
```

首轮预演 `preview-ost2kvxt` 合流 80 项、差异 48 项，程序集与指南检查均通过。预演并非正式构建。正式构建使用 `PolishJoin06/SHA256SUMS` 冻结摘要。发布前必须通过 `validated.json`、`restored.json` 及 `PolishCapture06` 所出的同版 D3D11 三主题隔离实录核验，再由 `publish` 新建可玩目录、ZIP 和同名摘要。

预热日志以退出码 0 结束。已确认无工程锁，`Library/ScriptAssemblies/DnfPixel.Campaign.dll` 在位，1,583 份输入与 `parent.sha256` 逐件匹配。无需重复初始化。追加 `TownFrames.cs` 与 `TownLook.cs` 来源检查，并在 `campaign.py` 中检查成品程序集的 `ShopButton → TownAction`、可点击/禁用分支、`ButtonText → DrawText → ButtonTextLift` 实际调用。字面边距仍依据实机原图核验。须以按钮组并入后的新摘要执行 `build run-polish06 --approved <冻结摘要>`，再执行 `restore run-polish06`。

token 用量或压缩阈值不可读取，无法精确判断 90%；本组状态由总协调统一交接。
