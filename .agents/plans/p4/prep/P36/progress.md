# P36 · J34 发布源码整备预演

2026-12-26 上海，D:/dnf，master@0ae590c。J26 发布对照在私有副本接 P22 → P30 → P31 → P20，四程序集离线编译、设置 104 项与迁档 123 项通过。[结果](results.json) SHA-256 `7e150633fccf97f41ee71a6d01702c2cfb046fd9ac24f1b17172c97ac6bdfc33`。只写本包及 `.agents/tmp/p4-prep-p36/`。这是 J34 的源码输入与复验入口，未形成 v1.0 同版包。

## 重建和指纹

工程根执行 `python -B -X utf8 -u .agents/plans/p4/prep/P36/prepare.py`。需 Windows Python 3.11+、Git、Node、.NET 8、Unity 2022.3.62f3 的离线 Roslyn 和 Mono、J16 Bee 引用，且能为自己的合成目录设置 ACL 和创建测试链接。[inputs.sha256](inputs.sha256) 逐件锁定 23 个外部输入，相对 `.agents/`；启动与结束均校验。默认核开发清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`，只复制发布对照五目录。每次新建独立目录，终端打印 `P36` 和 `Workspace`。本轮 `T=.agents/tmp/p4-prep-p36/run-86bhqn7l`。

| 树 | 项数 | 清单 SHA-256 |
|---|---:|---|
| `.agents/tmp/p4-j26/release/Project` 原件 | 2154 | `951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6` |
| `T/integrated/Project`，同级 `candidate.sha256` | 2156 | `3f9d9e3b4ef26a754ada8bb290f6da55b19bc0e99b53dfee39431b21c593629d` |
| `T/run-l5_tlq3m/Project`，同级 `prepared.sha256` | 1414 | `62f3d714ec93152b7c1d45c91ac4dc82f503236a7fd3e83b75888648834ffd53` |

试接 `pilot-9lir7efn/run-_1lgzqqh` 和最终入口隔离源摘要相同。战役规则 `0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096`，存档 v6、名册 v2、W2、音画/键位各 v1、大厅 `L|1|` 只代表 J26 练习。

## 接线和验证

- [prepare.py](prepare.py) 先给新副本贴 P22。P30 原补丁在 `M4Game.cs:42` 实际拒绝，脚本只改其 J25 旧回调上下文，保留 `first => world.OnHomecoming(first)`；`T/entry.patch` 记录适配。`CampaignDataFolder.Open` 在名册之前执行，再用同一目录打开键位和音画。[Integration.patch](Integration.patch) 将迁档提示移到音画、衣橱初始化之后，并在迁入发布前检查未出战及归档席的主备是否都缺失。缺失则不发布，保留旧树供恢复；单备可继续，双损走既有 J20。未改任何存档协议。[合并差分](changes.sha256) 共 11 项。
- P31 在进程内重定向临时根，剔除 MCP 等 5 个包、核对 401 个被移除 GUID，用 C# 9 独立编译 1/183/49/10 份源码，仅既有 4 个 CS0169。P20 复查三份运行程序集和 4 个索引 461 帧，无开发标记、无安装目录写档提示。717 个 GUID、14 个场景引用、配置指向和三组 Node 导表检查通过。独立夹具引入 `j56/lab` 触发 `SOURCE_HASH` 与 `DEV_TRACE`，重复贴 P22 失败；这两处及原 P30 冲突均属预期拒绝。
- `T/events/replay.log`：P22 原事件，仅在离线壳补遇到衣橱切换即失败的 `CloseWardrobe`。显示延迟、试用超时和失焦、音频设备事件、改键冲突、写锁恢复、本机 127.0.0.1 双席练习设置期间空操作，共 104 项。键鼠、显示、音频为替身。
- `T/migration/run.log`：P30 原场景仅适配私有目录与 W2 `Load` 后写 `WardrobeLook`、逐席核 bits 与肤色，加 [Integrated.cs](Integrated.cs) 共 123 项。中文含空格安装目录真实 Windows ACL 拒写、首启即退、三席双职与归档、P21 v5→v6 原件、写锁、链接、双损、迁入中断；非出战席缺主备先拒绝，再以单备重试。迁入后锁定音画回退、改键解锁重试、重启读回、独立备份核对。未决旁档只证字节保留，未模拟 J29 权益结算。

## J34 与回退

正式 J33 发布源齐后给上述命令追加 `--project <.agents/tmp 下新候选的 Project> --pin <独立记录的同级 candidate.sha256 摘要>`，须未接 P22/P30，接点漂移先复核，不能强套。正式构建组取新 `integrated/Project` 与该次 `integrated` 摘要，按 [P31](../P31/progress.md) 的 `ship.py prepare` 重新在其专属工作区整备，核对两次 `prepared` 一致后才进入获授权的构建和 [P20](../P20/progress.md) 实包检查。P31 Editor 路径保护保留，不能从 P36 目录启动构建。

回退直接弃用本次目录。已在 `T/rollback` 逆贴三层差分，移出两项新增，复原各修改文件并与未变项合算得原 2154 项摘要；运行结束再核三树。用户档回退保留新旧整树，按 [P30](../P30/progress.md) 在空缺位置恢复同版本完整副本。未动真实档、根工程和其他包，未提交、外联、启动 Unity/Player、发布。真实启动、UPM、设备、实听、实体双机、真人和同版权益仍待 J34/J35 等验收。token 用量或压缩阈值不可读取，无法精确判断 90%；仅在独占范围交接。
