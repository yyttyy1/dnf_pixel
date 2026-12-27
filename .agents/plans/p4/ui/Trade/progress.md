# Trade · 2026-12-27 交 Hub / 龙

按更新后的单机目标，冒险册「交易」(T) 提供当前角色报价准备。显示金币、背包分页、材料可用量、预计余量和装备/任务物/养成预留原因。可放入一种流通材料与金币、替换、逐项撤回、清空，切页清空；未连接时明确提示，仅在内存预览，单机没有交割或模拟买家。拍卖、邮箱和寄售订单不参与直交易。

- 接入：J34 → WinSword/Entry → Ledger.patch 与 Ledger、Economy、Auction、Mail → 本目录 `Runtime/*.cs` 四件到 `Assets/Campaign/Runtime/Features/Market/` → Hub 的 `DrawTrade(Rect)`、`CloseTrade()`、`TradeKeys()`、`TradeBack()`。无需改共享文件。回退由 Hub 移除 Trade 菜单并排除四件，保留任何 `.duo` 档。
- 双人接口：独立主机用 `ProgressionService.TradePair.Create/Open` 指定 `.duo` 专用路径与两枚不同、稳定且有序的角色 ID；两席服务只属于该档。创建 `TradeSession(pair)`，两端各执 `Left` 或 `Right`。`M4Game.BindTrade(seat)` 仅接受与 `game.Service` 完全相同的服务，连接端负责掉线时立即 `seat.Disconnect()`。不存在配对时绝不把单机角色导入或拼接。任一改价撤销双方锁定和确认，双锁后换核对票号，必须先显示核对页才接收交割按键。按席位固定顺序锁服务，两边各重算 Ledger 报价，再一次原子替换含双方完整档、版本、序号和交割收据的文件；损坏、占用、角色或快照变动拒绝交割，不自动回退到已失效旧余额。
- 复验：`python -B .agents/plans/p4/ui/Trade/check.py`。隔离 `.agents/tmp/p4-ui-trade/check-vi1wpgde/`：J34 + Ledger、Economy、Auction、MarketMailBox 与本页离线编译 234 件，3 条原有 `CS0169`；合成档 prepare 46、另进程 reopen 17 项通过，Ledger.patch 逆向成功。含单机不改磁盘/内存、角色隔离、预留和撤回，双人改价、单方重复确认、断开、战斗、写锁、新旧并发、重开旧请求、错席及损坏拒读。剑士、召唤师金币 100/200 → 110/190，矿石 30/0 → 27/3，木料 0/40 → 4/36，双方账本仅各递增一次。
- 未验：独立合编不含 Entry 与 Hub 最终封包；未开 Unity/Player，没有键鼠实机、双机、网络传输或掉线回调实测。单机 Campaign 不绑定双人服务。上下文 token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界仅记录于此。
