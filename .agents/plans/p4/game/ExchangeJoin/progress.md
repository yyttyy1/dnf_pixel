# 联机寄售入口与客端 · 2026-12-27 上海

`D:/dnf`，本体预接增量。仅在独立副本操作。进入暮铃镇 → 冒险册「交易」(默认 T) → 右上「联机寄售」。房主填写昵称、端口并创建，队友填房主局域网 IPv4 和同一端口加入。两端同一套 900×450 页面，均可浏览 NPC 与玩家商品、寄售、撤余单、领取成交邮件。支持鼠标、方向键、交互键核对再确认、普攻键切页签、Shift 加左右键调价。切页或退出场景断开；失焦时取消未提交确认，网络继续轮询。断线后原房主重新建房，原角色重新加入，自动核对在途交易。没有修改现有剑士单机包。

**合入顺序**：在 Hub `sword-revtwq0e/Project` 的私有副本上先放 [Exchange](../Exchange/progress.md) 三份 Runtime 与对应 `.meta`，再应用 [ExchangeJoin.patch](ExchangeJoin.patch) 并把本目录 `Runtime/*.cs` 三件及 `.meta` 放到 `Assets/Campaign/Runtime/Features/Market/`。或者直接使用 [wire.py](wire.py) 的 `wire(project)` 锚点，二者只选一种。稳定 GUID 用 Hub `add_meta`。完整副本和差分见 `.agents/tmp/p4-game-exchangejoin/join-mq9cs6i2/`。待总装接点：`LobbySession` 可选市场消息回调（寄售 `M|1|`、练习 `L|1|`），`M4Game.Trade` 的入口、`TownHub.HubFind` 注册独立页 187、`TownAtlas.SetAtlas/TickAtlas` 生命周期、`M4Game.OnDestroy` 退出释放。其他模块若改同一文件，只合这些锚点。

**账本与身份**：房主使用 `TradePair`，左右席分别绑定本机和远端 `ExchangeSeat`，两端均用 `ExchangePanel` 和 `ExchangeGuest`，所有交易由房主重算；`TradeSession` 面对面报价与单机 `AuctionBook` 仍独立。`DataFolder/duo-market/` 按名册角色隔离本机标识，按房主/队友的有序组合保存 `.duo`；昵称、房名、地址和端口不影响归属。首次空档一次原子发放每人 90 金（第一章三场标准金币），房主矿石、队友木料各含养成预留和 5 份可售余量。只在这对角色的独立双人档内可用，不能向单机或其他双人档转账；不把现有档拼接导入。新建其他搭档后回原搭档不增发。当前联机寄售是单独房间，未合并到远征战斗奖励或联机角色成长。

客端确认后、发送前持久化待发指令，收到匹配回单才清理，掉线或进程重启从同一角色和搭档的 `.pending` 恢复。房主按两边账本版本、席位和订单重核，主动推送货架变更，过期的核对页自动取消。主机保存成功后若回复丢失，再次提交相同指令只返回已保存结果。

**证据**：从工程根执行 `python -B -X utf8 .agents/plans/p4/game/ExchangeJoin/check.py`。`join-mq9cs6i2/report.json` 对应 `Project` 1,569 件，`candidate.sha256` 摘要 `63d773bd33d8fe93c18afd850e848d578f7ed90900407b20860f8b98adb30c89`，`delta.sha256` 11 件摘要 `4d834ea04d6b6e546a8594c971738a309c82583dcf8253c94ad6bc1b54258513`，796 GUID 无重号。四程序集按原分组 1 / 255 / 49 / 10 件离线联编通过，只有 4 条原有 CS0169。`tests.log` 摘要 `cd351e52b713a4b506a00e56ab2b9b9bb85542b240b1f67b28bbfee100b71a1b`，三进程 16 + 40 + 22 = 78 项通过。使用原 `LobbySession → LanPeer` 真 TCP 127.0.0.1 与两端界面模型进行测试：

- 房主挂 4 矿，客端付 18 买 2，主机保存后客端未读响应就断线。跨进程改昵称、重新建房后原档逐字未变，客端余 72，卖家单领后余 108。房主撤余 2，客端正在复核的旧报价自动取消。
- 客端挂牌 2 木，房主买 1，客端撤 1、领 8；再向 NPC 花 16 买木，双方余 100 / 64，均无新邮件。
- 切换队友另建档买卖、再切房主、最后重开原双方，旧双人档和单机档逐字不变。原练习大厅握手仍通过。

**回退**：逆用上述 5 处共享文件差分，剔除本目录新增的三份脚本与 `.meta`，保留双人档和待办。已在 `undo/Project` 执行，`rollback.sha256` 与 Exchange 输入 1,563 项完全相同，摘要 `81cde373b69f6ae45ad0ae10d5006eda3433705ee7b58d06ac49a425402b9576`；再排除原 Exchange 六项后对应 Hub 1,557 件完全相同。未启动 Unity 或 Player；真实画面、实际键鼠及异机局域网待验。未写 Git 或真实角色档。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅记录在此。
