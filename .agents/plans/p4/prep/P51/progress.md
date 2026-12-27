# P51 · 暮铃镇居民外观 · 2026-12-26 上海

已完成隔离预制、接线与离线重放，交龙。正式 M-NPC 仍等 M-SKIN 和 V13 同版验收。工作区 `D:/dnf`，Git `master`，仅写本包及 `.agents/tmp/p4-prep-p51/`，未改正式工程、上游或共享记录，未提交、发布、读写真人档、启动 Editor 或 Player。

## 接入与停用

在 `.agents/tmp/` 的独立候选副本先放 P33，再执行 P34 的 `apply.py`。然后 `python -X utf8 -B .agents/plans/p4/prep/P51/apply.py <候选Project>`。脚本核六套 J26 原图及接线锚点，增加四份 Runtime、生成 ResidentModAtlas.cs 和五个 .meta。只在候选内将 P33 `SkinModManifest.Name/Json` 设为 internal，复用其名称和严格 JSON 校验、文件检查、PNG 解码及 J26 SaveJson。另改 ResidentStreet 的显示选择与居民页入口、TownAtlas 切页清理、M4Game 销毁清理。未复制探针或作者样例进游戏。改图需新核对应 basis，来源不明时停止接入。

「冒险册 → 居民 → 居民外观」按当前居民和造型浏览，预览与街头贴图分离。确认、恢复原版只写本机 `settings/residents/<resident>-<skin>-idle.txt`；校验、独占写锁、同目录临时文件回读、原子替换及备份，旧窗口和未来版本禁止覆盖。刷新重读整库并销毁派生贴图；主档、原头像、交互、物品、任务及奖励不读 Mod。安装格式、固定 ID 和版本见 [协议](protocol.md)，目录上限 32 项，保留解码像素最多 12 MiB。未装或删包刷新后整组使用内置；重装可恢复原选择。完整卸载可先点恢复原版后移走包。若合流失败丢弃接线副本，回到 M-SKIN + V13，保留本地包和偏好。

`ResidentModView.Resolve(resident, skin, original, hasIdle)` 返回当前整组贴图，仅匹配有效内置 1536×64 原图。P45 已获锚点。V14 测试时另把 P62 `atlas/06A.png` 放进候选 `Assets/Resources/P4/idle/`，P51 追加 `--guard-sha fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb` 后再接 P45 的实际选装；guard/06A 与 guard/06B 各自记录，06A 内置缺失传 null 回内置 06B，不借用 06B Mod。P52 可复用 `ResidentModChoice(directory,key,label,issues)`，key 为可信文件 stem。

## 复验与证据

根目录执行 `python -X utf8 -B .agents/plans/p4/prep/P51/replay.py`，使用本机 Pillow、Git、Unity 2022.3.62f3 附带 Roslyn / Mono、J26 引用、P33/34、P62、P65 样例及临时链接创建权限。独立作者验包 `python -X utf8 -B .agents/plans/p4/prep/P51/verify_packs.py <包含Mods的目录> <.agents/tmp内已建工作目录>`，空集或任何异常返回 1。P65 的 `ginkgo-tea` 通过真实 C# 读取。

实跑 `run-43b6m1kz`：[输入指纹](inputs.sha256)；[输出](checks.txt)。核 J26 `e5583e76…` 清单及其中实际使用的 243 项，J26 开发 + P33/34 + P51 共 194 份 C# 9 联编通过，仅既有 M4Game 三条 CS0169。离线 Mono 用 Unity 调用记录器跑接线后的真实 ResidentStreet、ResidentStories、居民页及加载器：默认六套 1,219 项，另载 P62 真图生成七键表 1,224 项。两轮分别隔离 27 个坏包，并核 33 项超限、身份错配、缺尾帧整组回退、删除重装、恢复备份、写锁、冲突、预览取消和上传失败。六人 × 24 帧 × 交付前后 × 前后景 × 原版/启用比较 UV 与绘制来源，首帧额外核点击、名牌与交谈内容。样包和合成档分别 153、178 个文件前后散列不变。

[实图对比](comparison.png)：上排原帧，下排 C# 读取后首帧；依次 01A、02B、03B、04A、05B、06B、06A。03B 是 P65 银杏茶，其余为通道互换测试图，非美术提案。已逐字节比较整组上传缓冲与 Pillow 合成图并目检方向、脚点和轮廓。只校验透明度、登记与时序，无法判定任意作者 RGB 所绘握姿是否合理。未实测真实 GPU、原地转场、完整 P45 灯会切景、网络或实体双机、真人操作与发布；离线记录器不等于 Unity 实机验收。token 用量或压缩阈值不可读取，无法精确判断 90%。交接仅本包，由龙统一归档。
