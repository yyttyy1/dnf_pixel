# 暮铃镇委托册 · 2026-12-26

四章各两份讨伐、一份首领委托。自动追踪，通关后可领章并佩戴对应称号，再点可卸下。四名首领各有额外挑战：清房时生命至少 75%，本章首领章镀金。只作纪念，不发经济奖励。旧角色按已通关房间恢复讨伐进度；历史血量未知，不补镀金。图像复用 `P4/beast1..4` 的 12 张基础图集第一行。

合流：复制 `Runtime/BountyBook.cs`、`Runtime/BountyHud.cs`；`M4Game.Awake()` 在 `game` 建好后 `game.Signal += ObserveBounty;`。镇内父级 900×450 分组中调用 `DrawBounty(Rect area)`，名牌可取 `BountyTitle`（空串表示未戴）。需要名册组 `RosterSavePath()`、`RosterName`。每个角色场景重建时重新绑定独立的 `save.json.bounties` 和 `.bak`；先校验暂存再原子替换，文件占用时不改变佩戴，损坏文件另留 `.damaged`。

`EnemyDied` 的 `TargetId` 只在当前敌群中匹配 `InstanceId`。镀金还需同次战斗匹配 `RoomCleared` 和主档 `clear:<node>`。如主档结算阻塞，结算完成后回委托页可保存镀金。讨伐数来自已经结算的房间里每个固定出生位；当前主线需全灭才清房。勘察、重复信号、重试、练习和联机不额外计数。若将来允许跳怪通关，需要改为记录实际击杀名单。

复测 `python -B -X utf8 .agents/plans/p4/bounty/verify.py`：Unity 2022.3 Mono 编译冻结 M4 的 75 个脚本、名册及委托（仅 `ReloadRoster` 使用桩）；在私有临时档用测试专属 `partial` 调真实伤害和清房事件，16 房 29 击杀、重复信号、失败重试、结算阻塞、临界血量、佩戴重开、切角色、占用与损坏恢复等 63 项通过。未启动 Unity 或 Player；实际点击、在城镇名牌显示和根工程合流由主会话验证。未触碰用户档。

token 用量或压缩阈值不可读取，无法精确判断 90%。本记录仅在独占包内交接。
