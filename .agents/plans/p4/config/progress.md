# 38 · 四章表源与导出

2026-12-26 上海，`D:/dnf`。用户要求推进到可玩的完整游戏；本组独占 `Config/Campaign/`、`Tools/export-campaign.mjs` 和本记录目录。主会话追加授权导出 `Assets/Data/Campaign.json`，未改旧表或玩家档。使用 [操作说明](../../../../Config/Campaign/README.md) 对 30 张 CSV 执行 `node Tools/export-campaign.mjs --check`；默认导出 `Assets/Data/Campaign.json`；加 `--tables` 单独导出 `Assets/Campaign/Runtime/Adventure/CampaignTables.cs`。两个命令均可追加 `--verify` 只读校验。主会话负责实际挂载、Unity 和成品。

首版运行 `node .agents/plans/p4/config/verify.mjs`：私有临时目录内重建，19 个 JSON 数组和 C# 六组数据及提示完整保留。与 `.agents/tmp/m4-sound-win64/Project/Assets/` 下 `Data/CombatConfig.json` 和 `Scripts/Adventure/CampaignTables.cs` 逐字节一致。初始 JSON 90,270 bytes，SHA-256 `59cd4d94707ff303003ce3f4ff334c03d1a25834cb46e24016d16c52c6c3c8c2`；C# 18,620 bytes，SHA-256 `08eecebf25d509da519f65a062a65ee95d82ed200b3561cfd6a488dca2b2e789`。无 B 的机器仍可运行导出，无需私人候选或编译器。

实测修正后，`ChapterSpawns.csv` 的 `C3-02` / `c3-02-hammer`（`rift_warden`）由 `(439,500)` 移到 `(510,500)`，与另一只怪的起始横向间距由 31 增至 102，缓解重叠。当前 JSON SHA-256 `b027e395cc811be267f351eddae40db947d71137a0186cd516289ebf4d84116f`。重新导出与深比较确认仅此一处不同。验证脚本只允许 B 的这一处差别，C# 与 B 仍一致；正式两项导出物 `--verify` 均通过。

24 种主线路径，1–90 必得经验累计 76,433，隐藏奖励不作为升级门槛。异常样本 12/12 被拒，先前文件保留，旧配置目标拒写，过期对照失败。正式 `Assets/Data/Campaign.json` 只读 `--verify` 通过；原 `node Tools/export-config.mjs --check` 通过。本组未启动 Unity，不代表实战难度、实际画面或人工验收。token 用量或压缩阈值不可读取，无法精确判断 90%。
