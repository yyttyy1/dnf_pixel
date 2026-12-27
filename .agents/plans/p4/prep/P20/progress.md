# P20 · Win64 发布清单与回退预演

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。**预检工具已交 J34/C1；没有 v1.0 发行包，未做发行放行。** [任务单](../future.md) · [J34/J35](../../journey/next.csv) · [旧版 ZIP 校验器](../../../v1/distribution-check/check.py)。仅写本包与 `.agents/tmp/p4-prep-p20/`。没有启动 Unity、Player、连接外网、操作玩家档、提交或分发。

## 复验

在工程根目录用 Python 3.11+ 标准库（实跑 Windows Python 3.13）：

```powershell
python -B -X utf8 .agents/plans/p4/prep/P20/replay.py
python -B -X utf8 .agents/plans/p4/prep/P20/projects.py .agents/tmp/p4-j50/run-6xsufltr/release/Project --pin 4316587684c422682258060d4139e45200dd997776368cafa94378909d075610
python -B -X utf8 .agents/plans/p4/prep/P20/projects.py .agents/tmp/p4-j50/run-6xsufltr/development/Project --pin e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf
```

第一条重读所有原件，在专属临时区新建唯一 `run-*` 和两对合成锁；第二条应返回 0，第三条应返回 1。`--synthetic-only` 仅复跑 CLI 反例，含真实 J50 两版的四份站姿索引，仍需保留这四个文件。退出码 0 为本项静态检查通过，1 为不匹配或读错，2 为参数错误。

[原件结果](../../../../tmp/p4-prep-p20/run-9_2t2uz8/originals.json) SHA-256 `c26cb95e9158087a08a4485dd88ca031cf49cb676a24e902490118d4dea924a2`；[合成结果](../../../../tmp/p4-prep-p20/run-9_2t2uz8/synthetic.json) `04c19ded3b6a6052aaeb9be2acb22913ce4d4734f862b8edc4c7d503c357bb7a`。`.agents/tmp/` 是本机复验材料，迁机要另行保留相同输入。原件路径与 SHA-256 固定在 [replay.py](replay.py)、[projects.py](projects.py)，校验器本身固定为 `15f5ceadf708f1be819c907b549e4f4ceed30b6a895a895f093814e7f643eba9`。

| 只读输入 | 本轮实际结果 |
|---|---|
| `.agents/backups/m4-play-20261225-201534/` 历史 ZIP `ae497f41bd17d9ef51a13cebcbe7a5754205da7a12f4a91bdc2ca0b39eb40d67` | 历史规格 127/127，86,630,124 字节；直接流读重建 `Player.sha256` 与原件逐字节相同 `e904a8d57e3b0793bb2b5267d611ed5078668ea02d86e4b2352230042485cacd`。当前规格应拒绝：未列两个独立程序集、两项流资源与《已知限制》。 |
| `.agents/tmp/p4-j16/player.sha256` `43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b` | 原 `Project/Builds/Campaign/` 154 项，152 项逐件匹配；按路径主动跳过且拒绝 `MCPForUnity.Runtime.dll`、`Dusk Dojo_BurstDebugInformation_DoNotShip/` 内 1 项；`ScriptingAssemblies.json` 仍引用 MCP，不能删掉一个 DLL 就转发。 |
| `.agents/tmp/m4-gm-build/Player` 实际开发构建 | `Assembly-CSharp.dll` `338314365751a9db96296f70bf2382606dd47eba0e9be2c6ed0b639f75a5a055` 命中 GM；另有开发连接配置、WinPixEventRuntime.dll 和 69 条本地痕迹。 |
| `.agents/tmp/p4-j23/Project` 1,994 项 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` | 逐件核对 J23；分别覆以 J50 的 56/67 项增量清单，在内存中重建期望值，与上述两份五目录工程逐项相等。 |
| J50 发布配置 2,035 项 / 开发配置 2,046 项 | 2,033 项完全相同，开发多 `P4/j56/lab` 及元数据 11 项；同路径双职站姿 `index.json` 各异，开发剑士 30、召唤师 300 帧均多 `grip/off/key`，去掉这三字段后完整 JSON 相等。发布配置镜内 330、镜外 131 帧无检查字段。两版均为工程，非 Player。 |
| [P31](../P31/) 另交两份隔离源 | `.agents/tmp/p4-prep-p31/run-o1kdo96i/Project` J50 1,293 项 `2718c0c2a85a8f8b8772003dae1f1dc959e011dfa8f602f0a036b5bcb018cb68` 通过资源门。`run-4kpm4a7h/Project` J25 1,256 项 `b7c250618432d87d84e90264a074278d41bb35ccb60f9163429ef56b85a6a035` 摘要匹配，合流前缺 J50/J56 双职四个索引，当前规格按预期拒绝。均仍提示安装目录旁写档。 |

**CLI 39/39，8 项应通过、31 项应拒绝。** 中文和空格目录/ZIP、两次归集一致、P31 归集摘要漂移、清单不可覆盖、错版/错摘要、同长改字节、缺战役 DLL、空场景、空 GM/测试/lab 目录、测试档/名册/衣橱侧档、开发启动配置、GM 和动作检查符号、跨 1 MiB 边界的资源路径、真实 J50 双版站姿内容嵌入模拟 TextAsset、未填写说明、双向清单损坏、回退方向已验证。合成 `Campaign.exe` 等均为无执行内容的短字节串，不证明 Windows 可启动。

## J34 接入次序

1. J33 与 J26/J30 同版基线锁定后，合入 [P30](../P30/) 用户目录、[P31](../P31/) 隔离构建准备；以实际最终五目录摘要运行 `projects.py <Project> --pin <SHA256>`，保留 `source_sha256` 与 `rules_sha256`（`Assets/Data/Campaign.json`）。门槛覆盖 `Assets Config Packages ProjectSettings Tools`，J50/J56 资源索引、特殊路径与构建选项。若仍提示 `INSTALL_RELATIVE_PROFILE`，须先处理写档位置。仅构建组使用 P31 的非开发构建、程序集与白名单证据。
2. 填写 [玩法说明模板](templates/玩法说明.txt) 与 [已知限制模板](templates/已知限制.txt)，使用 UTF-8，去掉 `【模板】`、所有 `{{...}}` 和无关条目。由 P31 归集到 `<stage>/Player/`，两个说明放在 `Campaign.exe` 同级。`<stage>` 不得夹带其他文件。不得提前把模板当成发行说明。人数、职业、迁移、设备、显示和听感只填同一候选证据。
3. 先 `audit`（完全只读）再 `freeze`（仅写新的 P20 专属临时子目录）。`--player-pin` 使用 P31 独立交付的 `collection.json` 中的 `playerDigest`，正式冻结必填。二者的输入根、版本号、五目录/规则表摘要、存档和协议版本必须来自本次构建及上游锁版记录。这些元数据由调用方提供，工具不能由 EXE 反推出源码版本。`freeze` 输出 `Player.sha256`（相对 Player，UTF-8、LF、两空格分隔、路径排序）和 `release.json`（固定清单摘要及版本）。把返回的 `pin` 即 `release.json` 的 SHA-256 **另存于独立的 J34 验收记录**。不要在复核时从被检目录重新生成可信 pin。
4. 仅由后续构建组形成实际 ZIP 与同名 `.sha256`（一行摘要加两空格及 ZIP 文件名），由预检组用 `check` 复核压缩包和外部解压的干净副本。保存报告中的 ZIP 指纹，与构建组独立记录核对；同目录 `.sha256` 只证明彼此一致。只读检查不解包、不移动和删除文件、不启动游戏。

PowerShell 调用形状（路径、版本、摘要和 pin 由当次证据赋值；`$lockDir` 必须是 `.agents/tmp/p4-prep-p20/` 直属新目录）：

```powershell
$tool = '.agents/plans/p4/prep/P20/release.py'
$meta = @('--player-pin', $playerDigest, '--build', $buildId, '--source', $treeHash, '--rules', $rulesHash, '--save', $saveVersion, '--protocol', $protocolVersion)
python -B -X utf8 $tool audit $stage @meta
python -B -X utf8 $tool freeze $stage --out $lockDir @meta
python -B -X utf8 $tool check $zip --lock $currentLock --pin $currentPin
python -B -X utf8 $tool check $extractRoot --lock $currentLock --pin $currentPin
python -B -X utf8 $tool rollback $oldZip --lock $oldLock --pin $oldPin --from-lock $currentLock --from-pin $currentPin
```

`$currentLock` 和 `$oldLock` 取各自 `release.json` 路径。当前规格仅适用 Win64 Mono；清单内关键文件见 [release.py](release.py) 的 `REQUIRED / CURRENT` 和原校验器 `startup()`；变更后端、入口或分包布局时由 J34 重审。按项目名和已知字符串检查裸文件、托管程序集、未压缩 Unity 资产片段与开发字段；不能识别任意改名、混淆、压缩或未知嵌入物。独立白名单、真实构建日志、GM 路径与实机复核仍必需。

## 回退、待验与说明填写依据

- `rollback` 是只读预演。先核目标旧包与两套独立锁、清单，列出需恢复、仅新版、内容替换和源码/规则/存档/协议变化。`applied=false`，存档及协议兼容性始终 `UNVERIFIED`；同版、错版、错 pin 或缺件须停止。C1 补丁不得原地叠拷；使用独立完整旧包和更新前对应档案备份，保留当前整档，交 G12/P21 验证迁移和重读、交联机组验证错版互联拦截。工具回退仅弃用此预检输出，旧工具、工程和玩家档未修改。
- J50 的 `M4Game.DataFolder` 明确使用游戏旁 `CampaignProfile`。P30 预备接入的目标是 `Application.persistentDataPath/CampaignProfile`，Windows 通常在 `%USERPROFILE%\AppData\LocalLow\<公司>\<产品>\CampaignProfile`，实际路径需同版确认。首次迁入需能读到旧游戏旁的整个目录；原件和用户目录 `CampaignProfile.backup-<id>` 保留。已有有效用户档优先、不合并；不完整档或未完成迁入先恢复后重读。不能把旧档装进发行 ZIP。P30 的合成 ACL 测试不代表实机结论。
- 目前没有本次 v1.0 同版实机人数证据。J24 本机双端不能填作实体双机。J34/J35 待验：干净设备中文路径与只读安装启动、存读、换机、旧档恢复、断网、显示回退、失焦、低帧率、设备实听、J08/J18 真人与 J24/J31 实体双机互换房主；未验人数关闭。12–18 小时只属目标。不得把开发预检写成发行或联机放行。

token 用量或压缩阈值不可读取，无法精确判断 90%。按 P20 独占写区仅在此交接。
