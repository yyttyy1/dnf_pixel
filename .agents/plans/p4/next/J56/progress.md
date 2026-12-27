# J56 · Unity 试衣镜与角色肤色

2026-12-26（上海）｜已交独立补丁和隔离联验。仅写 J56 与 `.agents/tmp/p4-j56/`；未接共享树、未开 Unity 或 Player、未访问真实玩家档。交付清单 [evidence.sha256](evidence.sha256) 8 项，SHA-256 `22fe5ad88f83c35304545622811086c7b5e95613ded1e8421fbf82cdf38b087d`。

## 接入

在 `D:/dnf` 使用 Python + Pillow、Node 与本机 Unity 2022.3.62f3 托管工具。对全新的 J16 或 J20 副本执行 [apply.py](apply.py)，只接收 `.agents/tmp/p4-j50/`、`p4-j23/`、`p4-j56/` 下的 `Project`。发布与开发使用不同副本，不能叠加。示例：

```powershell
python -B -X utf8 .agents/plans/p4/next/J56/apply.py .agents/tmp/p4-j50/release/Project
python -B -X utf8 .agents/plans/p4/next/J56/apply.py .agents/tmp/p4-j50/development/Project --lab
python -B -X utf8 .agents/plans/p4/next/J56/check.py
```

覆盖 J16 原 `Features/wardrobe/{Wardrobe,WardrobeStore}.cs`，增 `WardrobeMirror.cs` 和 `WardrobeLab.cs`；`Adventure/TownAtlas.SetAtlas` 离开即 `CloseWardrobe()`，`Adventure/CampaignHud.ChangeOutfit` 快捷切袖不更改肤色。原始脚本或接点冲突时中止。生成确定 GUID 的 `Assets/Resources/P4/j56/`，Point、Clamp、无 mipmap 或压缩。输入为 J49 的图集打包函数、J16 导入模板与动作表、J46 握点、J47/48/53/54/58 原分层与 J55 换色数据。无需往战役复制原始 PNG、浏览器脚本或重放夹具。

- 玩家：仅站街，方向从斜侧依次右、背、左、正，转动沿用帧相位。剑士每向 6 帧 / 1680 ms，召唤师每向 60 帧 / 6000 ms。武器读已提交的 `activePresetId → weapon → itemId`，空手为 `none`。剑士可试两袖，两职业都有「皮肤颜色」、重置试穿、确认穿戴。皮肤 ID 与 J55 同序：`original / porcelain / peach / honey / bronze / chestnut`。每个部件按源路径、原格、蒙版和色阶换色，武器保持原色，先换色后叠层。
- 编辑器或开发构建的 GM 工具：在 `--lab` 副本用 `UNITY_EDITOR || DEVELOPMENT_BUILD` 才编译。默认仍为玩家界面，点「动作检查」进入。上一组/下一组、前后逐帧、暂停、¼ 速、转身、主副握点、全层/藏武器/仅武器。剑士另有 22 组 573 帧（城镇走跑与过渡、战斗九类、三渡、四解锁技，横斩 520 ms 仅逐帧）；召唤师另有 14 组 96 帧（走跑与过渡双向，左右起停帧数不同按进度切换）。J16 只存整图的动作标「旧合图 · 原色」，只校验姿势和握点，不模拟不存在的分层；召唤师尚无独立战斗分层原稿。普通发布构建编译剔除调试字段、标签和逻辑，默认打包也无动作检查目录与握点数据；没有 URL、存档或运行时 GM 布尔入口。

## 存档和接线范围

`RosterSavePath()+".wardrobe"` 按稳定席位独立，未写 v5/v6 主档。只读打开 `W1:0..3` 不迁移，保留原两位偏好，低位控制袖子，旧剑装高位不覆盖实装。确认时写 ASCII `W2:<0..3>:<skinId>:<Base64 SHA-256>`，摘要覆盖末个冒号之前的内容。独占写锁、过期读检查、同目录唯一临时文件、Flush 与回读校验，再原子替换。坏主档回备份，重写时坏件另存 `.invalid.<GUID>`，保护有效备份；双损用原装原色，读入失败、版本过新则只读。仅 `canvas.Outfit` 验图与写档成功后发布内存状态。切角、离开衣橱和失败丢弃草案，已提交搭配不串色。

**J50 仍需接镜外。** `M4Game.WornLook` 是当前席位已提交的值快照，`WornSkinId` 返回稳定字符串。城镇、白石小径、战斗、终局和肖像在 J46/J49 投影时附加同席位已提交肤色，出战冻结，换角重建。试穿的 `wardrobeDraft` 永不外传。可在独立视图 `new WardrobeMirror(game.P.classId)` 复用站街层，调用 `DrawStandingFrame(rect, view, frame, WornLook, visual, flip)`；`rect` 是完整 256×192 等比目标，view 0–4 顺序同上，frame 从 0 起由外部时钟选；只有剑士斜侧允许翻向。不得用试衣镜时钟推进实战。外部未覆盖的 J16 整图与召唤师战斗素材仍需对应分层和蒙版，不能对整张图染色。镜外目前仅保留原 J16 袖装赋值，不能把本包算成全场景换肤完成。

## 实测

执行 [check.py](check.py) → `.agents/tmp/p4-j56/verify-2768x5hd/`。核 J16 `f58242db…c4d60` 与 J20 `3409d79a…05ef1` 清单下涉及的战役脚本。发布 154 源、开发 159 源用 Unity Player 引用与 C# 9 联编通过，仅 `M4Game` 原有 3 条 CS0169。检查发布程序集无 `ToggleLab / DrawWardrobeLab / TurnLab / 动作检查` 且无调试资源；开发版反向验证。两份脚本与试衣镜资源的 `assembled.sha256` 摘要分别为 `041cef27778c1732648f14a98b7d2aa446350e9050a2be6b1ae41920b0206167` 和 `eb2472c64753b65524b2e9955817e2d329479ddca5205bcf9bd462b8004bf74d`。

[Replay.cs](Replay.cs) 用 Mono 调实际试衣镜与文件系统，模拟 Unity 绘制和外部战役；双职业同名不同席、A→B→A、原色、旧档四值、新档六色、试穿/重置/取消、快捷换袖、空手、战中拒写、写锁、资源失败、原子替换失败与临时文件清理、并发旧实例、主坏/备份单存/双损/未来版本均通过；主档样本未改。开发额外逐帧至尾 573+96，顶点与纹理范围重放通过。[pixels.cjs](pixels.cjs) 还原打包裁片，对实际 `J55.apply` 做 5,949 组图层/颜色 RGBA 对照，全同。非 Unity `JsonUtility`、导入、实机渲染或真人点击验收。

token 用量或压缩阈值不可读取，无法精确判断 90%。本包独占记录，公共交接由龙统一维护。
