# M4 等级上限迁移｜隔离验证通过

2026-12-25，`D:\dnf`，基线 `master` / `ffbfc53`。仅本目录内的补丁和独立回归；没有应用到正式文件、提交 Git 或合并其他模块。未进入 Unity，也未用真人档测试。

## 复验

在工程根目录用 Git、Python 3、Node 和 PowerShell 7.1+ 执行，工作树需仍为套补丁前版本：

```powershell
git apply --check --whitespace=error .agents/plans/m4/level-cap/level-cap.patch
python .agents/plans/m4/level-cap/verify.py
```

两条命令实测退出码均为 0。脚本在本目录新建唯一 `run-*` 目录，只复制 CSV、配置说明、导表器、Combat/Progression/World、四个必要的 Input 源文件和 M2/M3 测试。补丁指定 `--directory` 前缀，只作用在副本上。脚本在副本里导表和编译 C#，临时档与备份也在副本，结束清理。加 `--keep` 可保留镜像并打印路径，仅供主会话检查或后续联调。

## 实测与边界

- `level-cap.patch` 覆盖 9 个文件。`Config/CharacterProgression.csv` 的 90 行数值逐行对照 `../progression/CharacterProgression.draft.csv`，Lv.1–9 整行与旧表一致。Lv.1→10 累计 1,880；Lv.10→11 需 500；Lv.89→90 需 1,478；Lv.90 `ExpToNext=0`，总计 76,433，基础生命/MP/攻击为 960/431/120。同步修订 `Config/README.md`。
- `Tools/export-config.mjs --check` 与导出均通过，Unity 与网页 JSON 对照通过。另跑 18 个 fixture：装备、地下城、世界交互允许 Lv.90、拒绝 Lv.91；缺行、重复等级、越界、零/小数门槛、满级非零、累计经验或单笔掉落越界，以及未知技能/配方/功能/装备槽均拒绝。失败不会改写已导出的三份文件。
- `CombatConfig.cs` 的 `expToNext` 改用整数。`ProgressionCatalog.cs` 校验 90 行连续性、整数门槛、累计上限；陈旧的十行导出会在开档前被拒绝。`ProgressionM2Tests.cs` 原有存储恢复测试只构造一行等级数据，改为传入真实导出配置，保留原断言。`ProgressionM2Tests` 和 `WorldM3Tests` 均 PASS。
- `ProfileCodec.cs` 负责等级范围、负经验和满级余量的结构检查。`ProfileStorage.cs` 由 `ProgressionService` 绑定当前经验表，对正式档、备份和临时档统一检查未满级经验小于当前门槛。无配置单用 `ProfileCodec` 或 `ProfileStorage` 时只做结构检查。保留 v2 envelope，沿用已有 v0/v1 迁移。`LevelCapTests.cs` 实测三种版本的合成 Lv.10 档读取不改文件，+499 写档重开，再 +8 → Lv.11 余 7；既有世界、装备、技能、奖励和请求记录按原版字段保留。校验和正确但等级 0/91、负经验、余量等于门槛、超 Int32、满级有余量均回退有效备份。双坏档打开时未覆盖原件。
- `ProgressionService.cs` 的 `internal int AddExperience(GameProfile profile, int amount)` 只对事务候选档调用，返回实际入账 XP。每次只结算刚升到的等级，不补发旧档过去等级的解锁，不自行写盘。逐级验证全部 89 个阈值、一次跳至 Lv.89 余 1,477、再给 `int.MaxValue` 只入账 1；连发两笔 `int.MaxValue` 封顶、不溢出，满级余量与继续入账均为 0。负数使事务失败，原请求可重试，成功后不能再领。`LevelCapTests` PASS。

## 待主会话汇合

1. 补丁只保留正式表已支持的解锁。`deferred-unlocks.csv` 逐项留存 Lv.10–90 的 20 个待接入标记，含四项技能和 `recipe.forge_steel`。解锁白名单没有放宽；技能、功能、配方和装备槽接好且有测试后再逐项加入，以免旧角色静默获得未上线内容。若需向已跨过门槛的旧角色补发，需另定显式迁移规则。
2. 主会话若采纳，先协调共享 `ProgressionService.cs`、存档与导表器的改动，再套用补丁并执行 `node Tools/export-config.mjs` 生成正式数据，随后复跑集成回归。保留 v2 只表示数据结构兼容，旧 M3 客户端仍不认识 Lv.11+，降级前需独立保留旧档。当前 HUD 满级仍会显示 `0/0`，建议主会话改为“已满级”。
3. 只证明曲线和存档可运行。正式三层奖励仍只到 Lv.4；章节奖励、旧 `floor:n` 差额和隐藏奖励原子领取由其他模块处理。按首章 1,880 预算，余下 74,553 XP 的可达性、技能选择与实际战斗平衡未验收。

当前 token 用量或压缩阈值不可读取，无法精确判断 90%；本目录是独占写入边界，阶段交接由主会话汇总。
