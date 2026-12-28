# 伤害数字 · 角色权益与礼包

2026-12-28，取只读 `run-polish01/Project`，交付 `overlay/Assets/Campaign/Runtime/Progression/` 的 `DigitStyles.cs`、`.meta` 和 `ProfileCodec.cs`（仅新增一行校验）。未改用户原件、冻结包、UI 或玩法。

`DigitStyles` 固定顺序：0 晷刻、1 霜棱免费；2 星裂、3 炽锋、4 珠露、5 街机通过礼包获得。20 游戏金币一包，当场随机解锁未拥有的一套，不自动换装，不占背包，全部获得后不再售卖。按角色已有随机盐、当前池大小和独立随机流选择，失败重试不重抽，不影响战斗或掉落。价格低于一章单关首胜 30 金，沿用市场预留额检查。

持久化沿用 v7 的 `unlockedFeatures`：`digits.own.2` 至 `.5` 记录永久所有权；`digits.use.1` 至 `.5` 最多一个，使用默认外观时移除启用标志。老档无需补字段、升版本或重算旧校验。无效编号、未知标记、未拥有却启用、多个启用标记均拒绝。`Buy` 和 `Equip` 在 `TryCommitAtomic` 的角色锁中验证预览目标仍是当前角色、战斗和回响状态；购买成功才返回外观编号、扣款并递增市场事务序号，触发已有主备同步。失败只返回 `-1`，不发放或扣款。

以 `PolishQA` 的旧版首胜实拍隔离存档副本作测试输入。`run-polish01` 原 Player DLL `4edb79c5ddfd3361d6cca071a2c551c02483d19b77b51ffaf7c4a9274b9fa62d` 通过反射读回并保存有新权益的档案，完整文件逐字节一致。校验了 v2 导入、v7 首胜 30→10、双角色 `.duo` 往返、背包商店购买、写锁回滚、过期订单和过期角色、切回默认仍拥有付费外观、损坏回退、四次不重复及第五次拒购。真实鼠标流程和正式玩家包由其他组验收。测试驱动与隔离输出在 `.agents/tmp/polish-digitsave/`，项目交接由主会话汇总。

复验命令 `python -B -X utf8 .agents/tmp/polish-digitsave/check.py`。Unity 2022.3.62f3 Player 响应文件编译，Unity Mono 独立运行 56 项断言全部通过；见 `.agents/tmp/polish-digitsave/check-be27eik8/check.log`。未取得准确 token 用量或压缩阈值，无法精确判断 90%。
