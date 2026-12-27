# P91 · 可选本机外观合编

2026-12-26 上海，`D:/dnf`，`master@0ae590c`。独占本目录和 `.agents/tmp/p4-prep-p91/`。本机可选增量，不作主线前置。已把入口通知 P88；正式依赖仍按 `journey/future/links.csv` 和 `mods/README.md`，M-SKIN 等 C1、M-NPC 等 M-SKIN 与 V13、M-TOWN 等 M-NPC 与 V14。

## 接入

取所需玩法层合编后的全新未锁定 `Project`，在冻结前调用一次：`run_path(str(PREP/'P91/join.py'))['apply'](project,15)`，返回这次写入的绝对路径列表。也可 `python -B -X utf8 .agents/plans/p4/prep/P91/join.py <工作副本/Project> --version 15`。限制为 `.agents/tmp/` 下 `p4-prep-p88`、`p4-prep-p91`、`p4-v14-join`、`p4-v15-join`、`p4-m-town` 的私有未冻结工作本。勿在 P88 阶段之间重复安装。安装器按版本在旁路预演，查同名文件、硬链接、索引及接线锚点，遇漂移停止。`12` 为 P80 + 角色；`13` 加居民；`14/15` 要求 P45 已接，含三类。

- P33 目录、偏好、校验 + P34 试衣及分层。用 [P80 实图指纹](atlas.sha256) 固定 61 项，重烘七本衣料，保留 P34 的六肤色共同不透明衣料规则。`j50/swordsman`、`j51/battle`、`j52/summoner` 已追加技能页，不复用旧版页签名。旧局部图的 basis 不符时照 P34 拒绝。新增 [OptionalMotion.cs](Runtime/Features/wardrobe/OptionalMotion.cs) 仅在追加页不可用时让整招转为同姿态系统的持械待机，防止部分特效帧缺页拖垮原配或在一招内闪回。只改显示，原招选择及战斗时序不变。
- P51 继续按居民 ID、造型和 24 帧整组读取。V13 走原 `ResidentStreet`，V14 起在 P45 的 `StreetImage` 中取实际 `ActiveSkin`，街坊面板同键，青棠 06A/06B 不串用。P52 原安装器接街区图，底图后、剧情层前按白名单绘四块，节庆槽看实际灯饰。包和偏好彼此独立，仅在本机生效。示例取 P35 `Mods/Skins/`、P65 `Mods/Residents/`、P66 `Mods/Towns/`，不随安装器写入任何玩家目录。

## 复验与回退

`python -B -X utf8 .agents/plans/p4/prep/P91/verify.py`，需 Python/Pillow、Git、.NET 8、J30 的 `compile.rsp` 引用、P51 所需的 J26 清单及 `.agents/tmp/p4-prep-p88/close/` 各阶段索引与 `objects.zip`。读取已锁定摘要，只从归档取参与编译和显示的子集。工程层回退丢弃新副本、恢复入口前快照，避免在共用源码上反贴；验证器另建 `rollback/` 逐项恢复并校验。游戏层可独立确认卸下皮肤、恢复原版居民、恢复原街景；移走文件需刷新或重启，重新装同 ID 后可恢复此前选择。

实跑 `.agents/tmp/p4-prep-p91/run-q1aqqq00/`。J30 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`。[输入](inputs.sha256) `6c747d98a0a6fab68a1c5a3fa5e4cfbfcdcffa6b03a7367db98c22d43030de11`；[证据](evidence.sha256) `282c0ef70fcda50b45c29d25d81b8cc26e51455243704377dd7767b47bd59983`。四版 C# 9 均通过，旧 M4Game 三条 CS0169；原始快照和子集回退一致，拒绝动作页漂移、同名文件及重复安装，不留半套改动。

| 快照 | 入口清单 SHA-256 | 取用数 | 合编源 | 差分 |
|---|---|---:|---:|---:|
| P80 | `db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0` | 306 | 253 | [53](12/delta.sha256) |
| V13 | `e8d72b38859aae131ed6c4f6c9298826c9551984f1296ff06fb54abc48bb542f` | 340 | 286 | [65](13/delta.sha256) |
| V14 | `1a3c3067b0538a5e2018f2b064da01261e9a46c91fe1b3027f76cd291bfd4239` | 356 | 303 | [75](14/delta.sha256) |
| V15-Archives | `c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446` | 443 | 327 | [75](15/delta.sha256) |

[V15 离线对照图](comparison.png) 左原配、右三包启用，上剑士、下召唤师。取 P35 赤枫行与星藤裙、P65 桂婆婆银杏茶、P66 锦鲤游街，按 `TownCanvas.Draw` 记录的 UV、坐标与上传像素叠加原图，已读图核实角色、居民、花砖同时变化。非引擎截图；略去程序阴影、章饰和地标等未接入记录器的图层。青棠两套额外测试帧仅在临时目录用本版帧换色构造，不作交付美术。

[实测](replay.txt)：两职 × 8 种开关 × 未修/修桥/修钟 × 关灯/铜叶/纸鸢共 144 组，保留原绘制顺序、坐标和 UV。加载真实掩码，`PrepareQuay`/`PrepareTown` 往返 16 次，镇外不留居民或街饰，返回西落点；另传三支线地图 ID 验证镇景门禁。两职五向六肤试衣 60 项；剑士两招双向 94 帧，召唤折返、回钩、踏垒双向 300 拍及追加步态 448 帧，842 项 GUI 与 Sprite 上衣料相符，逐页缺失时对应 842 项整招回待机并保留原配，瞬移四个透明帧按 `Conceal` 清层。三类写锁、四个缺文件、三包损坏、重装、关灯、缺灯图、06A/06B 换装和持久停用通过；合成档、备档和示例最后逐字节一致，生成贴图及精灵归零。

记录器复用 P34 的模拟手持实例、输入和渲染壳，实际执行本版加载器、面板、街景和动作分层；更换招式以姿势和信号表驱动，未跑整场战斗或支线通关。未启动 Unity/Player，实体双机与真人效果、同版签收另验。未写上游、根工程、真实档，未提交发布。token 用量或压缩阈值不可读取，无法精确判断 90%。此文件为独占区交接，交龙统一归档。
