# J07 首章离线检查

锁定独占工程后，在 `D:/dnf` 执行：

```powershell
python -B .agents/plans/p4/next/J07/Checks/run.py --sha256 <J07五目录指纹>
```

默认读 `.agents/tmp/p4-j07/Project`，可用 `--candidate` 指向同一私有目录树下的冻结副本。指纹与 J06 一致：`Assets / Config / Packages / ProjectSettings / Tools` 下逐文件原始字节取 SHA-256，按相对路径（`/`）排序，拼成 `哈希  路径` 和 LF，整体 UTF-8 再取 SHA-256。先复制并比对，所有检查共读该镜像，最后复核原件及镜像。输出仅在 `.agents/tmp/p4-j07-checks/case-*/`：`project.sha256`、`result.txt`、`chapter.log`、`J03.log`、`J04.log`、`J06.log`。需 Python、pwsh 7.4+、Node、本机 Unity 2022.3.62f3 的 Mono 编译工具、已冻结的 `p4-baseline-1226` 夹具。

- `chapter`：复用 J01 的 `TrailProbe.cs`、`probe.ps1` 及冻结的 `BattlePilot`。仅调整本地测试副本，改键换为 V / T（Q 已绑定借风），逐字节比较主备档并扩展为 [Chapter.cs](Chapter.cs)。普通、桥、钟各跑默认和改键两次；绕行、返镇、撤战、锁首胜与重试使用 J01 真实回调片段。随后通过导航掩码、`TownWalkV02.Move` 和实际按键选择验公告栏、取消、写锁、修复互斥、重启、第二次出发。默认键从南门、改键从修复原址走勘察、简报、同一首领。测敲钟、普通胜利灯景、两房补打零经验及首次物品。普通路线另测受击战报和重试清理。战斗由按键驱动，不注入胜利事件。
- `J03`、`J04` 使用原 `verify.py --candidate`，`J06` 使用原 `check.py --candidate ... --strict`；三个脚本及所需夹具逐字节复制到私有目录，避免它们在原包旁建临时文件。J03 / J04 另有合成事件与旧档夹具，J06 是静态可达性及配置检查。任意子项非零或指纹不符均不放行。

本轮[锁版实测](result.md)已通过。这里不覆盖 Unity、Player、实机键鼠、画面或真人 J08 验收。72 路长回放另见兄弟目录 `Replay/`。token 用量或压缩阈值不可读取，无法精确判断 90%。
