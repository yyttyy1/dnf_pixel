# WinSword · 旧合成档迁移与终局首胜

2026-12-27 上海，`D:/dnf`，`master`，记录时 HEAD `cc5f7a28`。十页五景候选 `run-uzww46nv` 的 **v6 迁入 → 终局首胜 → v7 重开通过**。使用既有 `replay.py` 及本目录的 [resume.py](resume.py) 续验，三个 D3D11 进程均有 IMGUI 重绘。新号旅程沿用 [原 QA 记录](../progress.md)，未复跑。

## 证据与边界

私区 `.agents/tmp/p4-sword-qa/summit-z57vkogl/`。同版 Windows `.rsp` 编译 249 源，原包 137 件与 `raw.sha256`（清单摘要 `9bfc6268d587e42411b7918209ee40a01fa0b6ad3c03fbcd152c70d517e80615`）相符，原包前后指纹均 `3fdf76cc3c0429b6ccf62b69395ff01b6ded52e337b8b86975433a28db3272e0`。仅测试副本使用独立产品名、测试 DLL、离屏透明宿主、重定向存档与自动输入。未接触玩家档、真实键鼠或原包内容写入。日志含 D3D11 PresentFrame 时序提示，不评价延迟、真人手感、音频或未注入的原 DLL 操作。

- `readfinal.log`：旧合成档 `p4-solo-player/close/trial-fag6sw_d/profile-readfinal` 的 5 件原始文件、私有安装目录旧档、独立 `User/CampaignProfile.backup-*` 与用户目录同名文件全部逐字节相同。旧档指纹 `2c01cd5648780aac0997d041814904189c2314c953f52ee545c09d52199f1dd9`。读入时磁盘角色档仍 v6；仅额外生成只读 `save.json.v6.original`，字节等于旧角色档。重开后旧档、独立备份及只读原件仍一致。
- `finale.log`：起拍、错拍、倒流、折线、返照、留痕六段各有 `bossTexture=silencer`。第 2314 帧 `bossHp=0`，第 2317 帧返回 `SouthGate` 并记录首胜，第 2344 帧确认退出。保存后角色主档和轮换 `.bak` 均为同一 v7。与 v6 比较完整 payload，仅追加一次 `ending:ENDGAME_TRIAL` 及新增 `market`：`revision=0, round=5, chapter=4, seats=-1, exchange="", stock=[], orders=[], mails=[]`。符合 `ProfileCodec.Decode` 和 `MarketBook.Start`，16 场、0 回响胜场，按三胜一轮折算。50 级、0 金币、36 条已领奖及其余字段不变。
- `ended.log`：独立进程第 5 帧显示「已通关 · 再战 · 抹平者」。`profile-finale`、`profile-ended`、最终用户档均为同一 6 件，重开逐字节不变。私区 `summit-evidence.sha256` 共 41 项，清单 SHA-256 `7104e92e24222f434e343ed9e79e6a349d1a6f91e895164ab82283fa5a1a3e2e`。

## 复现

原脚本在 `readfinal` 已得到 Player `PASS reopened`，随后因预期文件集为旧 5 件而退出 1；新版 `V3Original.cs` 会多保留第 6 件只读原件，且首次写档会初始化 v7 市场。续验脚本核对原件内容与属性，只在比较的预期侧补齐该市场的精确值，复用原 `play` 的 `finale`、`ended` 与全部首胜断言，退出 0。该结果不表示原 `--play summit` 单独返回成功。

```powershell
python -B -X utf8 .agents/plans/p4/solo/WinSword/QA/replay.py .agents/tmp/p4-win-sword/run-uzww46nv/Project --package .agents/tmp/p4-win-sword/run-uzww46nv/Project/Builds/Campaign --play summit --gui
python -B -X utf8 .agents/plans/p4/solo/WinSword/QA/Summit/resume.py summit-xxxxxxxx
```

第二条仅用于新建且已停在上述 `readfinal` 断言的目录，传入末级目录名（如 `summit-xxxxxxxx`），不要复用已完成的目录。原 QA 源及生产包均未修改，回退只需停用测试副本。token 用量或压缩阈值不可读取，无法精确判断 90%。
