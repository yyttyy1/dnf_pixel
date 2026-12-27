# 剑士单机 · 十项界面与五套主镇合编

2026-12-27 上海，`D:/dnf`，`master@0ae590c`。只交 `.agents/tmp/p4-ui-hub/sword-revtwq0e/Project` 供 WinSword 构建组复制。已通知龙和 `build_close`。不使用其他 `sword-*`、预览、`offline` 或 `undo-*` 作构建输入。

- `candidate.sha256`：1,557 件，`c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6`。`delta.sha256` 对比 J34 为 89 项，790 个 GUID 无碰撞。
- `inputs.sha256`：相对 `.agents/plans/p4/` 的 44 件，`a397e3a43dad8480a60b21aa97990db60e62ec7b46a7c5f958f34fe350606ff6`。原貌保留；春庭 `b74ef524b1ba`、雾港 `0eae71c11576`、雪松 `7b3d064ba5ff`、夜市 `f41c17b3f964`，四张独立 1536×864 不透明 PNG。
- `report.json`：`complete=true`、`missing=[]`、`player=NOT_RUN`。四程序集离线编译通过（Characters 1、Campaign 249、默认 49、Editor 10），有既有未用字段警告。`guide.txt` 含快捷键、交易限制、五镇切换与还原。

接入：根目录运行 `python -B -X utf8 .agents/plans/p4/ui/Hub/install.py --full`，新建隔离目录，校验 J34 `a75543b2…` → Entry → Route、Journal、Result、Items、Character → Economy、Ledger、Mail、Auction → Shop、Salvage、AuctionView、Trade → Hub 接线 → TownSwitch。`TownHub.cs` 管理按键冲突、焦点、退出与取消报价；`wire.py` 接冒险册、任务手记、桂婆婆商店与待领邮件数。任务引路沿用手记追踪；战后结算由原 `ResultMenu()` 进入。单机交易只准备和撤回报价。

回退：合编内置回退已执行，`undo-j3t7h8b5/Project` 与 UI 前 `entry.sha256` 1,488 件逐项一致，清单摘要均为 `4e0ee0a7f36601794881288b41880c2326722a7f9f1d2b20dddf04bbf4e29cf8`。需要再生成时使用 `install.py --undo .agents/tmp/p4-ui-hub/sword-revtwq0e`，先检查候选完整性，另建副本。J34 保持只读。

后续：Windows 构建、隔离实包画面、键鼠与事务回归由构建和 QA 组接续；真人与双机未验。未启动 Unity 或 Player，未读写真实角色档。token 用量或压缩阈值不可读取，无法精确判断 90%。
