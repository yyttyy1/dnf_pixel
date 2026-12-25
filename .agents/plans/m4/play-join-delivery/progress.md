# M4 20:15:34 铃庭环街与战场提示版 · Win64 交付

2026-12-25 上海，`D:/dnf`，`master` @ `ffbfc53`。已交[新包](../../../backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip)及[试玩入口](../../review-next.html#play)，入口已释放。完整解压到可写位置，双击 `Player\Campaign.exe`；南门按 Z 看路线，再按 Z 出战。详见[玩法说明](../play-world-join/玩法说明.txt)。

- ZIP 32,075,542 字节（32.1 MB），展开 86,630,124 字节。[压缩包 SHA-256](../../../backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.sha256)：`AE497F41BD17D9EF51A13CEBCBE7A5754205DA7A12F4A91BDC2CA0B39EB40D67`，PowerShell `Get-FileHash` 复核一致。
- 同目录包外 [Player.sha256](../../../backups/m4-play-20261225-201534/Player.sha256) 与[上游清单](../play-world-join/Player.sha256)的 SHA-256 均为 `e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd`。只读[冻结版 Player](../../../tmp/m4-play-world-join/Player/)，逐项校验后按清单创建 ZIP。严格 127 项，含 `Player/玩法说明.txt`，相对上版只新增 `Player/Campaign_Data/resources.assets` 路径。无个人档、改键、日志或测试文件。
- [验包记录](../../../backups/m4-play-20261225-201534/VERIFY.txt)：核对 ZIP 目录、唯一性、条目数与大小后，完整解压至新建的 `.agents/tmp/m4-join-delivery/unpacked/`，逐一核对相对路径、大小、SHA-256，127/127 一致。脚本与入口原件只留在同级临时区。未运行 Unity 或游戏；实机启动及回归结果见[上游交付](../play-world-join/progress.md)。
- `review-next.html` 顶部已换新版，保留 19:42:55 和 19:23:44 两版及旧链接。说明区分独立 Windows 版的跑步、街区图、仓库换装、修复确认与浏览器演示快捷键。交接时静态核验原有 `href/src` 全部保留，103 处本地引用（含背景图）、15 处页内锚点均有目标，显示的程序路径存在；原物品选稿聊天链接仅核对未变，未打开。选稿状态与改稿未动。

本次只交本地包及入口，未改正式工程、上游 Player、旧包、玩家档、共享记录，未提交或分发。token 用量或压缩阈值不可读取，无法精确判断 90%；依独占范围在本文件交接。
