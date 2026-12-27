# P38 · 双剑招与四处回访合编 · 2026-12-26 上海

`D:/dnf`，master@0ae590c。交龙供 V11、P39–41 和 P55 使用的**离线开发基线**。`T=.agents/tmp/p4-prep-p38`，只读 `T/Project/`，同级 `candidate.sha256` 摘要 `7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b`。`T/build-0v674vrr` 和 `T/build-jimriw7t` 均从 J26 开发版重建得到同一 2,214 项清单，[84 项差分](delta.sha256) 为修改 35、新增 49，未删除。下游在各自独占区复制使用。未提交。

## 接入

[join.py](join.py) 核 [93 项输入](inputs.sha256)（相对 `.agents/`）和上游清单，完整复制 J26 `e5583e76…7f00e`。J43 五门、J51 和 J52 已在 J26 内，不重贴。按 P23 `SwordForms.patch`、`Runtime`、重导表及双校验、`SoloCore.patch` → P32 原安装器追加动作层、技能试招和终局绘制 → P28 `wire.py`、P24–27 原源码图集和 P28 战役/视图 → P38 轨道约束顺序接入。在 P38 子进程内将 P32 的临时区根限定到当次新副本。P28 接入器按 `AfterRoom()` 路径保留原五门，新增实物对照其 J43 版清单；合成夹具和中间差分未进入 Project。两次编译各 196 份战役源码，C# 9 开发模式，只有 M4Game 原有 3 条 CS0169。复建另核 750 个 GUID、294 个 Resources 键、Campaign 场景 14 个引用。

- `DnfPixel.Combat.SwordForms.Lift/Arc` 即 `swordsman_star_lift`、`swordsman_far_arc`；Lv15/30、18/30 蓝、3/5.5 秒、主动装 F/G/H。`SkillLoadout`、`SkillTimeline`、`ProgressionService.TrySetSkill`、`SummonGrowth.Project` 沿用 P23，召唤投影先移除两剑招；`SummonPact` 和 `SummonBattle` 仍为 J26。`CombatConfig` 由 8 增至 10 招，新增 6 个动画、6 段、2 个命中事件；未授护石权限。单人仅第六段开核可用，按 `TrialGate.FormSlot` 锁定。装备、档案结构和协议未改；纪念仅用现有角色 `unlockedFeatures` 的 `cosmetic.side_hunt.1…4`。
- 脱钩车以固定方向逼近轨盾；远岫推离 48 可越过终点，导致下一步反向越走越远。`SwordContact` 在伤害结算后用 [HuntRail.cs](Runtime/HuntRail.cs) 排除 `side_hunt_2` 的浮空与推离，保留铁壳半伤和露芯双伤。裁剪编译 Combat 时带 `SideHunts/HuntRail.cs` 与 `Features/sword/SwordYard.cs`。其他三个精英仍按命中产生硬直或位移，只有破势或铃鸮触发 `HuntFrame.Interrupted`。解救后 `ClueHidden` 仍真，裂墙原址显示独立回访，挑战返回不触发普通房的 `AfterRoom()`。

## 复验

根目录执行，依赖本机 Python/Pillow、Git、Node、.NET 8、项目离线托管引用和原有 J26/J51 锁定输入。第一条每次在 T 新建 `build-*` 并校验同一摘要；第二条默认读 T/Project，也可在命令末加 `--home .agents/tmp/p4-prep-p38/build-jimriw7t` 指定新建目录。所有输出和合成档在 T。每套运行分进程。

```powershell
python -B -X utf8 -u .agents/plans/p4/prep/P38/join.py
foreach ($suite in 'cross','cut','hunts','sword','solo','poses','town','growth','dual','routes') {
    python -B -X utf8 -u .agents/plans/p4/prep/P38/verify.py $suite
    if ($LASTEXITCODE) { throw $suite }
}
```

| 复验及 T 下实际目录 | 同一摘要结果 |
|---|---|
| [交叉驱动](Verify/FormHunts.cs) `cross-u5k6930q` | [8/8](evidence/cross.txt) 以钟路合成进度从四处原址手装并重读，F 挑星与 H 远岫各挑战四章，按战役命令和旧反制通关；每场只增一框。12/23 拍命中、动作格 8/11，露芯 24/40。第 276 拍迎面远岫铁壳实伤 10，车停 166 并正常开窗。 |
| `cut-mkb8ymmp`、`hunts-y7u5ia22` | [引潮贝](evidence/cut.txt) 破势、铃鸮截令返蓝，普攻、挑星、远岫均不返；[双职四处 309 项](evidence/hunts.txt) 改键、空闲败退、重试、首胜写锁、放弃、重读、重复挑战与回响落点。首章救援和主线前置用合成进度。 |
| `sword-nhpxcao9`、`solo-dlt85mls`、`poses-kg2n8355` | [技能 19,584](evidence/sword.txt)、[单人 17,176](evidence/solo.txt) 与 P23 一致；[动作](evidence/poses.txt) 对照 P32 的 [432 拍](evidence/poses.csv) 逐字节一致，原版分层选择器、绘制替身，冻结 12 次。 |
| `town-c8x5n_l7` | [1,060 项](evidence/town.txt) J43/J26 双职五门、返镇、交班和隐藏；裁剪探针补依赖，将原救援后隐藏整处地标更新为“旧线索隐藏且回访可见”。216 条事件与 J26 相同。 |
| `growth-8eqftu9v` | [18 条养成路线](evidence/growth.json) 1,650 笔全部一致、270 场回响、9 对名册、v5→v6 及主备档，七表与 J26 相同。 |
| `dual-lh558nk6/recording/run-fbir3d9_` | [双职六路](evidence/dual/results.csv) 原按键录放到 Lv50，普通 16、桥钟各 14 战，每路 36 项。七份输出与 J26 相同。 |
| `routes-q65uf2hl/run-thu_js6d` | [剑士 72 路](evidence/routes/results.csv) 三构筑、三路与八分支组合至单人终局，录制与独立进程复放六份输出均与 J26 一致，含按键 `keys.bin`。 |

[复验入口](verify.py) 复用上游驱动，所有实体动作由离线指令输入；`hunts` 测试只在夹具替换物理读键后端。[附加结果指纹](evidence/checked.sha256) 相对 T；[包内指纹](evidence.sha256) 相对本包，日志归档统一行尾。失败时丢弃私有副本、从原 J26 和对应迁前档复原，不以旧程序覆盖新档。只交预制，V11 仍等 C1 后正式副本；未接 P23 可选远征及 J27/28/G10，不代验 J31/G12、正式升级、实体双机、Unity/Player、画面手感或发布。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占区约束在此交接。
