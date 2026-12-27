# P31 · J34 非开发 Win64 构建准备

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。**隔离源、离线编译与模拟归集通过；没有 Unity 新构建或实机结论。** 只写本目录和 `T=.agents/tmp/p4-prep-p31/`。未动根工程、其他副本、安装或玩家档，未提交、启动 Unity/Player、冻结或打包。实际指纹见 [results.json](results.json)。

## 已做与实证

- [isolated.py](isolated.py) 先按 `Assets Config Packages ProjectSettings Tools` 全量五目录核输入 SHA-256，拒绝链接、未知本地包、运行源码/场景/asmdef 等残留的 MCP 名称及 401 个被移除 GUID、调试资源和开发宏。每次全新复制，**从未复制 MCP 目录、Library 或旧 Builds**。副本移除 MCP、协作与两 IDE 根依赖，以及直接测试依赖；依赖图重新求可达集和最小深度。Newtonsoft 失去使用者随之退出；Collections 仍需要 test-framework → NUnit，保留 Editor 传递依赖但禁止进入交付清单。显式保留 ImageConversion（TownCanvas）、ScreenCapture（旧场景）、Physics2D、Physics 与 UnityWebRequest（J16 UI/VisualScripting 等托管引用）。
- 复用 J16 的 Win64/Editor RSP 中的 Unity 引用、宏与 UI 引用，重新编译副本的 Characters、Campaign、Assembly-CSharp、Editor 四个程序集，不借旧业务 DLL。J23/J25/J50 发布分别编译 164/166/171 份战役代码，另各 1+49+10 份，0 错误，仅原有 CS0169；原件及副本复核一致，meta 配对完整。J50 开发输入 `e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf` 被 `P4/j56/lab` 拒绝，须使用上游发布资产。P20 独立核对 J50 发布源 461 帧，J25 单独缺四个镜索引及安装目录写档问题均需合流解决。

| 只读输入及五目录 SHA-256 | 临时工作区 | 隔离源五目录 SHA-256 |
|---|---|---|
| J23 最终 1,994 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` | `T/run-5fhbv7oz` | 1,252 `5ae50c0661fec4708bcf5b6916c4149e28fef80549deeed0a3a63fa8acdf6721` |
| J25 参考 1,998 `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d` | `T/run-4kpm4a7h` | 1,256 `b7c250618432d87d84e90264a074278d41bb35ccb60f9163429ef56b85a6a035` |
| J50 `run-6xsufltr/release` 2,035 `4316587684c422682258060d4139e45200dd997776368cafa94378909d075610` | `T/run-o1kdo96i` | 1,293 `2718c0c2a85a8f8b8772003dae1f1dc959e011dfa8f602f0a036b5bcb018cb68` |

- [ship.py](ship.py) 和 [ReadRefs.cs](ReadRefs.cs) 只读扫描 J16 的 154 项，`43c0b2bbe9f0093a336309781a1b03716d695e2bb93667b0ab6895959225ad3b`。114 个程序集、500 条引用。排除两个开发链根注册后，静态引用闭包仍有 112 个程序集；仅 MCP 引用 Newtonsoft。J16 的两个 DLL、两项 `ScriptingAssemblies.json` 注册及一条引用均触发拒绝。指定 Burst `DoNotShip/.../lib_burst_generated.txt` 独留原件；运行时的 `lib_burst_generated.dll`、三份 Mono `settings.map`、CrashHandler、数据分片全部必需。[白名单](win64-mono.txt) 是当前 151 项暂定值，任何增减均阻止归集，须逐项核查新的实际构建和引用，不能先删文件过检。
- [check.py](check.py) 与 [Fixture.cs](Fixture.cs) 在 `T/fixture-wwd5d9g2/` 生成独立无代码 DLL、非可执行占位和中文路径，测试清单选择、原件不变、缺件、未授权新增、断引用、脚本调试、缺说明、重写拒绝；缺 Editor 证据及非 Win64 占位无法按正式流程归集。仅测试白名单复制的 151+2 项已交 P20 `audit --player-pin` 只读通过（177,327 字节，`4f35a717f09b03ffb981cc21d3bbb458aae61b048ea7202758086dfc20897934`）。模拟参数只用于接口校验，重新生成空 DLL 会改变指纹，不得作候选或冻结依据。

## 复验与 J34 顺序

根目录，Python 3.13、本机 `D:/Unity/2022.3.62f3/Editor/Data/` 的离线 Roslyn 和 Mono.Cecil、现存 J16 的 Bee 引用。以下前三条仅在 T 中新建副本或证据；`inspect` 针对 J16 预期返回 1。`prepare` 成功后输出独立路径、五目录摘要、战役规则摘要和 `prepare.json`。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P31/check.py
python -B -X utf8 .agents/plans/p4/prep/P31/ship.py inspect .agents/tmp/p4-j16/Project/Builds/Campaign
python -B -X utf8 .agents/plans/p4/prep/P31/ship.py prepare .agents/tmp/p4-j25/Project --pin 5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d
```

1. J33 锁版并纳入 P30、P22 等正式差分、发布外观和导表后，用同一 `prepare` 命令替换成正式源及其锁定摘要，记下 `prepared`。用 P20 `projects.py <run>/Project --pin <prepared>` 复核发布资源、写档入口。出现新包、asmdef、音频或 Unity 版本须先复核工具适配。
2. **仅待后续获授权的 J34 构建**：在上述新副本用固定 Editor 的 `-batchmode -nographics -quit -projectPath <run>/Project -buildTarget Win64 -executeMethod P31Build.Build -logFile <run>/unity.log`。检查退出码 0 及 `P31 Editor receipt SHA-256:` 日志。新增 [P31Build.cs](P31Build.cs) 只装在隔离源，复用 `BuildCampaign` 原 47 项音频导入检查，要求 Mono、无开发/调试/Profiler、Campaign 单场景、`BuildOptions.None`、构建报告成功且 0 错误。`raw/`、`raw.sha256` 与 `editor.json` 留在项目外。**待确认**：全新 UPM 实际解析是否改锁文件、Unity 导入与编译、报告选项和 GUID 与 boot 是否一致、发布包实际依赖及文件集合。源或输出哈希变化即中止，调整并重新准备，禁止手补凭据。
3. 备好 P20 的 UTF-8 `玩法说明.txt`、`已知限制.txt`（放 `.agents/tmp` 独立目录，据实填人数、限制等）。执行下方归集；`--receipt` 取上一步日志摘要。`collection.json` 记原件、输入、策略、玩家目录指纹。独立 P20 `audit` 复核 `staged/`，以后正式 `freeze` 同样必传 `--player-pin`。未核的 J08/J18/J24/J31、G12、只读安装、干净设备等实测仍按 J34/J35 单列。

```text
python -B -X utf8 .agents/plans/p4/prep/P31/ship.py stage <run> --prepared <prepared> --receipt <Editor日志摘要> --docs <说明目录>
python -B -X utf8 .agents/plans/p4/prep/P20/release.py audit <run>/staged --player-pin <collection.json的playerDigest> --build <构建号> --source <prepared> --rules <规则表摘要> --save <档版本> --protocol <协议版本>
```

回退：弃用本次 `run-*`，保留原件和证据，从上次锁定五目录再次新建；任何 `raw/` 和 `staged/` 都不覆盖。正式分发回退用 P20 的上一份独立指纹并另核保存兼容。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在此交接。
