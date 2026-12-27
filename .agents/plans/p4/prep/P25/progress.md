# P25 · 铜矿「脱钩车」 · v1.1 C3-2

2026-12-26 上海，D:/dnf，master。隔离开发包已交 P28，未开正式入口。挑战可跳过，原址 `shift_board` 的准入、回访、退避回程和一次纪念归 P28；本包只接受战斗帧，不读写存档、等级、奖励或剧情。

## 接入顺序

1. C1 之后由 P28 在同版候选导入公共 `Runtime/HuntFrame.cs`、`HuntBattle.cs`。本包的 [Elite2.cs](Runtime/Elite2.cs) 放在同程序集的 `Assets/Campaign/Runtime/SideHunts/P25/`，以 `new DnfPixel.SideHunts.Elite2()` 注册第二章，调用 P28 的 `HuntBattle`；[验证代码](Verify/CheckCart.cs) 不进包。
2. [elite2.png](Art/elite2.png)、[railshield.png](Art/railshield.png) 放 `Assets/Resources/P4/SideHunts/`，由 P28 统一产生 `.meta`。前者 1024×384，8×3 行优先，单帧 128，脚点从左上 (64,116)，32 PPU、Point、原尺寸；默认向左，`Facing=1` 镜像。后者 24×40，居中，左盾朝右、右盾镜像。源文件 [cart.py](Art/cart.py)，设计见 [DECISIONS](DECISIONS.md)。
3. P28 的 `HuntView` 用 `Guide` 和首帧作图鉴，`Cue` 提示方向。`prop/target` 是未对准/对准轨盾，`track` 是追踪虚线，`danger` 是锁定及车前剩余危险区，`ram` 是即时车体，`safe` 标示破绽。由真实轨迹绘制的[图鉴分解图](Evidence/guide.png)标了白色碰撞框和方向箭头，角色以已有站姿示位，供读招核对；不是 Unity 截图。
4. 回退：P28 在同一候选撤回第二章挑战注册、HUD 资源引用、两个图片及其 meta 和 Elite2；若四章是整体接线，则一起退回合入前候选。无本包存档迁移。

## 战斗规则

120 Hz。420 HP，车头先预读 24 拍，再追踪玩家纵深 120 拍。向左时引到上轨 (108,450)，向右时引到下轨 (1086,556)。车轴与盾中心纵深差 ≤20 即对准，实线锁死 64 拍后冲出，每拍 10 像素，终点不越盾。车体半宽 46、半深 28，脚点进入时只结算一次；普通命中 36，跳高 ≥36 可避，正面守势、护阵、相位走原战斗规则。出轨避伤和诱撞分开：撞盾停 240 拍，原伤害 ×2；没撞盾只刹车 48 拍，铁壳仍使原伤害减半。P28 先算角色命中，再推进怪帧，倍率对应下一次输入。

## 隔离实测

根目录执行 `python -B .agents/plans/p4/prep/P25/verify.py`（Python、Pillow、微软雅黑、.NET 8 和 G08 既有引用环境）。单测战斗可用 `python -B .agents/plans/p4/prep/P28/run.py P25`。美术改动后先运行 `python -B .agents/plans/p4/prep/P25/Art/cart.py`。最新结果目录 `.agents/tmp/p4-prep-p25/hunt-9i3wxgyc/`，包括两职逐拍 JSON 和 `silhouettes.png`。

锁版 J23 `candidate.sha256` 指纹 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。P28 公共接口、J23 配置和素材的逐文件指纹见 [inputs.sha256](Evidence/inputs.sha256)（相对 `.agents/`，该表 SHA256 `85f263400edc0566850d6cb4d5af78d4b1fa8062bc8dbc1290f7e70979c06dbb`）。

[执行结果](Evidence/results.txt)：双职均从满血 100 静止至第 971 拍、三次命中失败，原房重试后全程无伤通过。剑士第 4239 拍、8 次开窗，召唤师第 1456 拍、3 次开窗。两职均通过跳避、守势、轨盾与闪避各差一拍的四组合、锁线中撤退、重试清空、胜后拒绝重试、同一次普攻开窗 24 / 合盖 6 的实扣对比。24 帧均独立、脚点齐平、透明通道只有 0/255、无切边。验证仅输入 `CombatCommand`，未改角色位置/生命；重新开房按固定表盲放也在相同拍数无伤获胜。[剑士](Evidence/sword.csv)与[召唤师](Evidence/summoner.csv)的 `tick` 从 1 开始，方向保持直到下条记录，动作只按当拍。

未验：J26/C1 后锁版、P28 四章整合和纪念持久化、Unity/Player 显示、真人手感与职业平衡。两职上述时长是基础构筑下各一条输入路线，不代表最终平衡。未改共享工程、未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
