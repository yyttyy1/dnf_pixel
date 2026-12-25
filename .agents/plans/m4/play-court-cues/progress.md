# 第四章月痕深庭 · 战斗读招隔离包

2026-12-25 19:54（上海），`D:/dnf`，`master` / `ffbfc53`。候选通过离线编译、规则回放和像素遮罩检查，交 `m4-play-world-join` 汇合。未接入公共分流或正式工程，未开 Unity、改素材、配置、时钟、战斗规则和玩家档，未提交。

## 汇合

`apply.py` 的 `install(scripts)` 只新增 [Adventure/CourtCues.cs](Adventure/CourtCues.cs)，SHA-256 `157BA011E025724D593E3AD34E57DEDB5B258E52B83CE78C4AD79D68817CDB27`。只允许本组 `m4-play-court-cues` 测试目录或 `D:/dnf/.agents/tmp/m4-play-world-join/Project/Assets/Scripts`，验证依赖及路径、拒绝重复安装。其他 `.cs` 是离线测试夹具，勿装入游戏。自测只使用本组目录，未向汇合目录写文件。

1. `DnfPixel.Adventure` 内 `new CourtCues(root)`，传 `CombatSliceView` 自己的根。每帧先 `court.Draw(battle, stopped)`，再在原预警 `enabled` 条件末尾加 `&& !court.ReplacesWarning(enemy)`，仅过滤预警，保留敌人本体、阴影等。以当前对象引用识别施法者，支持墙和弧同时起手。`court_glint`、`court_drain` 保留原 `ResolveArea` 椭圆。
2. 退出战斗、隐藏视图时 `court.Clear()`，销毁视图时在根节点释放前 `court.Dispose()`。空战斗、非第四章、非战斗阶段自动清空。相同快照重复绘制含暂停不推进时间；暂停时切房或重试仍读取新状态。无事件出队、输入或规则回写。
3. 真镜的金盾在受保护侧，停转时改为薄荷色破盾；蓝色无影倒像仅取自 `CourtReflection`，斩散不取消真身锁点。预告墙暖色虚纹，实墙紫色实纹；按 `CourtWall` 两片存续与 `SealedAt()` 画封路区，缺口左右箭头随轮换及拆墙移动，不填充通道。核心金锁仅在 `CourtCoreOpen` 时变亮星。分昼弧沿 `TargetX/Y` 与 `Facing` 画前半椭圆，贴边只裁剪，坐标复用 `CombatSliceView.Position`、32 PPU。

## 验证

从项目根运行 `python -B .agents/plans/m4/play-court-cues/verify.py`，通过；最后一次私有副本 `.agents/tmp/m4-play-court-cues/run-8gmkm59t/`。读取 `m4-play-build/Project/Assets/{Scripts,Data}`，复制脚本与运行数据到本组，检查仅新增一个脚本、非法路径与二次安装失败，使用 Unity 2022.3.62f3 Roslyn 与真实 Unity 引用全量编译。`combat-c4/CourtEncounter.cs` 与基线一致。私有 `CourtTests` 只为新版 `C4-04` 的两个入口补显式路线，原用例全部通过。

- 离线 `RenderProbe` 仅替代 Unity 渲染对象，调用原位置函数与真实 `BattleSimulation`。真镜、倒影斩散、正面恢复和预警保留均通过。C4-A `[442,498]`、C4-B `[508,564]` 各 159 个整数脚点对应实际跨墙结果，各 57 个可通行，轮换和重试还原通过。拆上、拆下、双拆、施法打断均清除对应提示。
- 对左右朝向及上下贴边裁剪四组共 668,656 个像素中心，遮罩与真实 `ResolveCourt` 是否扣血一致。检查正面直径和远端边界；边界摆位与血量复位仅在单独测试夹具内。
- `C4-04 / C4-B` 另用 Lv84 无装备固定输入，绘制与纯逻辑两场逐步比对：4,109 步、169 条事件一致，34.24 秒通关、176 HP / 405 MP，核心开启 637 步、汲能预警 566 步、弧斩预警 573 步。暂停各重画 60 次不漂移、不新建精灵。切房、重试、战败、通关、空快照、重复清理及释放通过。

待汇合组验证公共分流、真机遮挡与可读性；离线采样不等同于 Unity 实拍。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占边界以此文件回交。
