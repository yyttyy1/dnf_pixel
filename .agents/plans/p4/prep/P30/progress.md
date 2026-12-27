# P30 · v1.0 只读安装目录与整树迁入

已交 J34 接入增量。2026-12-26 在 `D:/dnf` 的 J25 私有副本跑通离线编译、100 项合成 IO 检查和反向补丁。用户存档、根工程和候选均未修改。J34/J35 同一非开发包的 Windows 实机验收待做。

## 合入顺序

1. 只读 J25 五树 1,998 项：`5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d`。实际用到的入口、脚本、合成档与本包指纹见 [inputs.sha256](inputs.sha256)，路径相对 `.agents/`。依赖 J20 `CharacterRoster` / `ProfileRecovery` 和 J25 现有启动错误页；先在 J33 新副本核对 `M4Game.Awake` 及名册契约。
2. 复制 [Runtime](Runtime) 的 `CampaignDataFolder.cs` 与 `.meta` 到 `Assets/Campaign/Runtime/Adventure/`。从副本根对 [M4Game.patch](M4Game.patch) 执行 `git apply --no-index --check <补丁绝对路径>`，通过后去掉 `--check` 应用。补丁仅改 `M4Game.cs`；若上游改动则按调用位置手合。检查和合成档不复制进工程。
3. 在 `Awake` 的 `RosterSavePath()` **之前**调用 `DnfPixel.Adventure.CampaignDataFolder.Open(dataPath, persistentDataPath, isEditor, out notice)`，返回值只缓存到当前 `M4Game` 实例。`RosterHud`、输入和 P22 设置继续读取同一 `DataFolder`。场景重载会重新解析。保留 `DrawStartupError` 的「重新读取」，不在失败后初始化角色或键位。P21/J20 只在迁入完整目录之后处理版本；旧 M3 文件的手动继承仍走已有入口。
4. 反向应用 `git apply --no-index --reverse <补丁绝对路径>`，移出新增的 `.cs` 与 `.meta` 即回退代码；正式回退也可切回原候选。保留整个用户目录与旧安装目录，两份进度不自动回传。不要把新版本文件直接覆盖旧版角色。

## 路径、冲突与恢复

- 发布：`Application.persistentDataPath/CampaignProfile/`。J25 公司与产品是 `DefaultCompany`、`Dusk Dojo`；J34 须在 Player 实测实际路径并保持标识稳定。编辑器固定 `<项目>/.agents/tmp/campaign-editor-save/`，不取玩家用户目录。P20 发布包不得带上述目录、备份、迁入草稿或测试档。
- 首次只认 `Application.dataPath` 上一级的 `CampaignProfile/`。换目录安装时需把旧树**副本**放在新程序旁，或在首启前直接将整树副本还原到空缺的用户位置。绝对路径、父目录与树内链接逐层检查；当前面向 Windows 本地盘，拒绝相对路径、UNC、重解析点、路径重叠及同名文件。无旧档才可开新档。
- 锁 `CampaignProfile.opening` 只管解析与迁入。旧树只读，持有源文件读句柄，原件和每个角色的 `save.json`、`.bak`、名册、归档、设置、键位、衣橱、委托、历史副本及空目录一并保留。分别复制到用户根的 `CampaignProfile.pending-<id>-original` 和 `…-working`，逐文件刷盘回读比对 SHA-256、复核路径集合与名册、出战角色和写权限。先改名发布 `CampaignProfile.backup-<id>`，再同卷无覆盖改名发布 `CampaignProfile`。用户工作档不继承源文件的只读属性；迁入需要约两份旧树空间。
- 已有用户档优先，安装旧档不合并。主备双损仍进入 J20；名册无法读、只有设置、用户目录空但有旧档、或存在已完成备份却缺正式目录时，停止新建。先退出所有窗口，另存两边现场；核对最新完整存档后恢复用户整树，或移走空目录再尝试迁入。选择同一份整树，避免拼接不同进度的名册和角色。
- 占用、权限或空间错误：关闭旧版与其他窗口、恢复权限或空间后「重新读取」。未完成的 `pending-*` 保留供排查，不会作正式档打开；有旧源时重新复制，不信任草稿。备份已改名但工作副本尚在时也可重试。旧源缺失且有残留时先人工恢复；若确有孤立的 `.opening`，确认没有运行中的游戏后将其移走再重启。

## 验证记录

在仓库根执行 `python -B .agents/plans/p4/prep/P30/run.py`。只接受固定的只读 J25 与 P21 合成种子；沿用 J16 离线 C# 编译和 G09 五树校验、.NET 8 驱动。需本机具备创建测试符号链接和修改自己新建目录 ACL 的权限。每次新建 `.agents/tmp/p4-prep-p30/run-*/`，不递归删除测试目录。

最终实跑 `run-9sibxh24`：`before.sha256` 与 `after.sha256` 同为上列 J25 指纹，反补丁还原 `M4Game.cs` 原字节。Win64 参考列表编译 167 份运行源码通过，仅 J25 原有三个 `CS0169` 字段警告；第二次离线合编 168 份工程源码与 2 份检查源码。`inputs.sha256` 指纹 `1791936257988e2f38302724594d7842127ffd1850ebc39100ed5760d6a5a35b`，`run.log` 指纹 `7d77a327602be867fe977f3e23c5e5fdeb1fe3d24c40fcdcf7cd6eca0c50a8d0`。

| 实跑组 | 结果 |
| --- | --- |
| 中文路径、安装目录真实 Windows 拒写 ACL、空档首建与重载、编辑器隔离 | 通过 |
| 三席含归档、双职、只读原件、名册改名、主备、键位互换、1366×768 和音量、衣橱委托重载，三树逐文件哈希 | 通过 |
| P21 `seed.v5.json` 原样迁入，J20 升 v6，`.v5.original` 与独立原件核对，重启读取 | 通过 |
| 源目录拒读、用户拒写、独占文件锁、迁入锁、复制后名册失败、无旧源拒绝创角、恢复后重试 | 通过 |
| 非法路径、目录交叠、目标重名、空及残缺目标、父级与树内真实符号链接 | 通过 |
| 主备双损后 J20 另建新席、两次改名间的中断现场模拟、按键文件被占用 | 通过 |

未启动 Unity 或 Player；真实断电、磁盘耗尽、进程外在运行中动态替换路径及正式设备行为未验。J34 需锁新候选后重放，确认真实启动、提示可读性、切角、只读安装存读、设置与回退。token 用量或压缩阈值不可读取，无法精确判断 90%。
