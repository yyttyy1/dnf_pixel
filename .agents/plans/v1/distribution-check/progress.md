# v1.0 · Windows 分发预检

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。按[版本计划 §8](../../../../docs/版本详细计划书-v1.md)提前完成只读预检。复用 [M4 交付格式](../../m4/play-join-delivery/progress.md)；[check.py](check.py) 直接读 ZIP 或完整解压目录，不解压、不改包、不启动游戏。**M4 包 127/127 通过，合成用例 63/63 符合预期。**

## 在工程根目录复跑

Python 3.11+ 标准库，本机 Windows / Python 3.13。PowerShell：

```powershell
python -B -X utf8 .agents/plans/v1/distribution-check/check.py .agents/backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip --manifest .agents/backups/m4-play-20261225-201534/Player.sha256 --manifest-sha256 e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd --require 玩法说明.txt --json
python -B -X utf8 .agents/plans/v1/distribution-check/tests.py
```

- [20:15:34 ZIP](../../../backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip) 原件 32,075,542 字节：实测 SHA-256 `ae497f41bd17d9ef51a13cebcbe7a5754205da7a12f4a91bdc2ca0b39eb40d67`，与[包外摘要](../../../backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.sha256)相符。[清单](../../../backups/m4-play-20261225-201534/Player.sha256)摘要与命令固定值相符，逐项流式校验 86,630,124 字节，`errors=[]`、退出码 0。此前实际完整解压见原交付记录；本轮没有重新打包或解压原件。
- [tests.py](tests.py) 每次新建 `.agents/tmp/v1-distribution-check/run-*/`，只用合成字节，逐项通过子进程检查退出码与错误码。此次[本地明细](../../../tmp/v1-distribution-check/run-1xtgnbjd/results.json)为 3 个通过、60 个预期拒绝。Windows 普通路径输入含中文和空格的 276 字符 ZIP、327 字符 DLL 均通过；第三项通过为换目录、换入口的 IL2CPP 模拟结构。系统默认长目录创建曾失败，工具在 Windows 内部使用扩展路径，未改系统设置。
- 已拒绝缺文件、同长度改字节、多余文件、启动器或运行库缺失（含清单也漏列）、空启动器、错摘要、错包名、截断 ZIP、清单语法和重复项、大小写冲突、越级/绝对/保留名/尾点/反斜线等坏路径、ZIP 链接。即使清单也收录，`CampaignProfile`、存档、改键、偏好、日志、备份、调试符号、探针与工程痕迹等仍拒绝。检查基于路径及清单，无法辨别任意改名或嵌入资产内部的数据。

## 下个构建怎么用

1. `--manifest` 指向包外 UTF-8 清单，每行 `64 位 SHA-256` + 两个空格 + 相对 `Player/` 的路径（用 `/`，不含 `Player/` 前缀）。从上游独立取得清单摘要传入 `--manifest-sha256`。ZIP 默认旁读同名 `.sha256`（一行，文件名含 `.zip`），也可传 `--zip-checksum`。随包清单只能证明文件彼此一致，不能代替独立冻结的摘要。
2. 把首个参数换成 ZIP 或**只含应用文件夹的解压根目录**，例如 `D:\试玩 01\` 下应有 `Player\Campaign.exe`。解压目录模式省略 `--zip-checksum`。用初次启动前的干净副本；不对真实玩家目录运行，不清理任何文件。
3. `--folder Player --exe Campaign.exe --backend mono` 为默认值；可换名或改 `--backend il2cpp`。内置要求入口、UnityPlayer、boot.config、globalgamemanagers 和对应后端关键文件均列入、存在且非空。按实际版本重复 `--require` 增补操作说明、已知限制等必需文件。`--json` 输出机器结果；退出码 0 通过、1 拒绝、2 参数错误。优先修复清单或包摘要，再处理 `REQUIRED_*`、`MISSING`、`EXTRA`、`FILE_HASH`、`LOCAL_TRACE`、`BAD_PATH` 等具体路径。

**交付边界**：只覆盖静态分发检查。实际解压器与游戏的长路径兼容性、安装可写性、旧档迁移、失焦、低帧率、多屏、音频及实机启动仍由后续发行验收；IL2CPP 仅测合成布局。未启动 Unity，未动玩家档、旧包或正式工程，未发布、未提交。仅在本目录与独占临时区交接。token 用量或压缩阈值不可读取，无法精确判断 90%。
