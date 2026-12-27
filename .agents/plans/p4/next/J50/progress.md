# J50 · 双职业外观接线

2026-12-26 上海，D:/dnf · master。**独立增量，可交 J51/J52。** [实图对照](contacts.png) 从发布图集离线还原。未改共享工程、J16、J23、其他包、玩家档；未开 Unity 或 Player，未提交。此包不代表全动作画稿、导入、实际 GUI、性能或真人体验通过。

## 输入及重放

[stage.py](stage.py) 从 `.agents/tmp/p4-j16/Project/` 只取 `Assets Config Packages ProjectSettings Tools` 五目录。逐件比 1,924 项 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`，私有临时区依次执行 G50 → J20 → J21 → G08 → J38 → J57，1,967 项 `b3a858c23f21c285afeecc1dad311761139f554a399479a4adb00be664fa4006`；再重放 J23 正式差分与导表，1,994 项 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22`。使用修订版 `SummonArt.GroundFrame`，左跑支撑槽 28，右跑 16。仅在 `.agents/tmp/p4-j50/` 内重定向打包临时区；模块不落外包 pycache。

在 `D:/dnf` 使用本机 Python 3.13 + Pillow、Node、.NET 8 及 Unity 2022.3.62f3 托管引用。第一条从头重建和验证；后两条是合入选项，各自另备完整的 **J23 终版五目录** 新副本。只在 `p4-j50`、`p4-j51`、`p4-j52`、`p4-j26` 私有副本执行，不能在同一副本上叠两版。

```powershell
python -B -X utf8 -u .agents/plans/p4/next/J50/check.py
python -B -X utf8 .agents/plans/p4/next/J50/apply.py .agents/tmp/p4-j51/release/Project
python -B -X utf8 .agents/plans/p4/next/J50/apply.py .agents/tmp/p4-j52/development/Project --lab
```

[apply.py](apply.py) 内先调 J56 代码入口、再装 [J50.patch](J50.patch) 和同目录 C#，由 J46 原 `Projection.cs` 及 `visuals.csv` 生成同程序集投影和八个映射。[pack.py](pack.py) 使用 J49 裁片、J56 五向图集与 J55 蒙版；仅增量生成镜外动作 `P4/j50`，发布不带检查目录、握点或调试代码。开发副本另有 `P4/j56/lab` 且要求 `DEVELOPMENT_BUILD` 或 `UNITY_EDITOR`。回退直接弃用该隔离副本，重新复制 J23；仅反向应用补丁不能撤回 J56 及新资产。无需改主档，W2 侧档由 J56 单独管理。

| 独立产物 | 变更清单 | 五目录 SHA-256 |
|---|---|---|
| `release/Project` | [56 项](release.sha256) | 2,035 项 `4316587684c422682258060d4139e45200dd997776368cafa94378909d075610` |
| `development/Project` | [67 项](development.sha256) | 2,046 项 `e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf` |

最终锁表复验目录 `.agents/tmp/p4-j50/run-6xsufltr/`：`python -B -X utf8 -u .agents/plans/p4/next/J50/check.py --source D:/dnf/.agents/tmp/p4-j50/wired2/Project` 完整退出 0。输入为上述自建 J23 终版；两个五目录与前次逐项一致，离线对照图 SHA-256 `d88d0156f0d8f1e1e110d0345e38f54463f4e3d116153c222e693f23d5eeedd1`。

## 接线与证据

- [WornAppearance](WornAppearance.cs) / [WornHud](WornHud.cs)：席位、服务已发布 Profile、`activePresetId → weapon → instance → itemId`、`M4Game.WornLook/WornSkinId` 生成值快照。衣橱草案仅在镜内；装备候选用克隆档另算，装备页底栏并列实装与可装备候选。名册按预览席位目录和 sidecar 取值，切角等待新场景。试衣镜向双职开放，保留 J23 其余限制；入战/待结算锁定，退出后重投影。
- [WornBook](WornBook.cs) 先验整帧再绘；镇内、白石小径、名册、装备页走 IMGUI；战斗、试炼与终局走 [J49 适配](LayeredHeroSprites.cs)。同 `SortingGroup` 内固定前后光与五片，按帧换武器深度，握点、手指和脚只翻一次。J48 已含星团兔，禁再画 J38 原身与伙伴页；J21 契灵、护阵、位移风和地面影子独立。空手是显式 `-1`；缺兵器同帧空手并提示，缺动作回同职业同装备斜站 0，缺身体且站姿也不可用则整组隐藏并提示。旧整图只作开发动作检查的标注参考。
- [Probe.cs](Probe.cs) 与 [check.py](check.py)：实跑目录 `.agents/tmp/p4-j50/run-a8tjbdfd/`。两版各 171 份战役脚本与 Player 引用联编，仅旧 M4Game 三条 CS0169；发布/开发调试符号及目录反向检查，650 / 657 个 GUID。另在 .NET 将实际视图副本接绘制替身，保留真实服务、职业目录、选择器与侧档 IO；每版剑士 5,280 / 召唤师 9,360 次 GUI 与 Sprite 对照（含重复左右输入和命中保持，非独立画稿数）。双袖、六色、四把与卸下、候选、切预设、战斗锁定、写失败、空手、断图、持帧中断、A→B→A、W1/W2 与重读通过；开发镜逐帧 573 + 96。
- [pixels.py](pixels.py)：实际 J55.apply 与打包图层 5,949 次 RGBA 比对，发布与开发镜 8,888 片非空层相同。461 个镜外与五向帧键逐把核 1,984 个主副握点，原像素及镜像均命中，图集回填偏移 0 px；不等于实机缩放后测量。F1 v02 与 J47 横斩按原 35 帧，249 ms 是槽 17；520 ms 只供开发手动看终点。前后光共 70 片整幅 Alpha 及 Alpha 包围框内 RGBA 一致，框外全透明区的隐藏 RGB 随裁切舍弃。

## 待接动作

- **J51**：J53/J58 剑士 5×6 站姿、J47 横斩已接；战斗待机暂借 J53 同时间的六帧，仍需核战斗比例。J46 镇内其余 290 键用 `town` + `TownMotion.Look(...).Slot`（原号含空洞）；战斗除 X 外 247 键含六个原生战斗待机，其余 `walk/run/jump/hurt/A/S/D` 取 `poses.json` 各组序号，`cut` 为三渡 0–23，`j14` 取 `Motion.FrameAt` 0–62。待补原生分层、六色蒙版、前后光；336×186 解锁技需按原脚点 (100,178) 还原。未接片暂用斜站，故移动时剑士没有步态，非横斩技能也未呈现对应姿势。
- **J52**：J48/J54 召唤师 5×60 站姿，左右走跑 `motion` 32、起停/加减速/转身 `bridge` 64 都按 J23 原 `Page/Slot` 原向；战斗地面直用 `GroundFrame`。`hurt/blink/jump/cast` 等待双向分层、指令/合击细分与特效，新增时按 `face` 选择左右原图；当前回斜站，位移、契灵与风效仍走战斗逻辑。不要以手令层替换持杖层。P08–12 由独立包预制，本包未重做。两包只增各自职业资源与映射，合流由龙安排。

token 用量或压缩阈值不可读取，无法精确判断 90%。按独占范围仅在此交接。
