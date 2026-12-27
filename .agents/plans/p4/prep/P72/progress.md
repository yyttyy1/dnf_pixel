# P72 · 支线纪念展示 · 2026-12-26 上海

`D:/dnf`，`master@0ae590c`，V13-Join 独立预制。J26 + P30 + P57 + P72 临时副本通过 190 源 C# 9 运行时编译、197 源离线驱动编译和 [128 项重放](evidence/checks.tsv)。重建第二份副本后，六份证据逐字节一致。仅写 P72 与 `.agents/tmp/p4-prep-p72`，未提交。

看 [原图与渡口对照](evidence/preview.png)：顶图为雾帆插页，下面三列依次是旧渡口、已通水路、已完成迟归渡口；每列一对小图对比首航前后。双影的字由游戏字体绘制，预览只示意居中。素材为本包原创，见 [创作记录](DECISIONS.md)、[可重建源](Art/paint.py)、[透明图集](Art/keepsakes.png)、[索引](Art/atlas.json)。重绘命令 `python -B .agents/plans/p4/prep/P72/Art/paint.py`。

## 接入与回退

V13-Join 在已接 P30 和 P57 的独立副本执行一次 `python -B .agents/plans/p4/prep/P72/wire.py .agents/tmp/p4-v13-join/Project`。脚本验证路径及唯一锚点，生成 [12 项增量](evidence/changes.sha256) 含 `.meta`；V14/V15 沿用接线，P57 依版本开放。P45 预览沿用 `DrawLandmarks` 的坐标变换。P73 冒险手记和原 `StoryBook` 逻辑无需改动。

- [KeepsakeReader](Runtime/KeepsakeReader.cs) 与 [KeepsakeArt](Runtime/KeepsakeArt.cs) 只读 `game.Sides.State`，对照 `CharacterId == RosterId`，旧档无状态和切角过渡期不显示。M4Game 初始化回调，TownCanvas 按需共用一张 `Resources/TownV02/side_keepsakes.bytes`，使用原 Point/Clamp 装载与随场景释放。
- `StoryHud.DrawStory`：`MistSail` 开放“插页 · 雾帆”。合起返回原页，点章节直接跳回正文，正文计数、归灯、尾声和交班照旧。`LandmarkHud.DrawLandmarks`：`FerryLamp` 在世界左上 `(144,584)` 叠一盏暖灯，旧青灯仍由迟归渡口决定。`RosterHud.RosterDetails`：`MirrorBadge` 只显示在出战者姓名旁，不替换委托称号。缺图保留插页文字、名牌文字、原渡口。
- 撤回本增量用接线前副本，或按清单仅还原五处文件差异并去掉本包新增目录、图集及对应 `.meta`。保留 P57 的已领凭据和原档。

## 复验

仓库根执行 `python -B -X utf8 .agents/plans/p4/prep/P72/check.py`。本机 Python 3.13、Pillow 13、微软雅黑、Git、.NET 8、J26 托管引用；`--record` 仅用于更新本包证据。J26 `candidate.sha256` 摘要 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`；[全部源指纹](evidence/sources.sha256) 摘要 `df2f278ec95ace5326a76db8a51c5d25eaf8f69adb571da347d73dc45c41eb69`。复用 P19 构建入口，P30 的 J25 补丁只在临时区对齐 J26 的 `ShowHomecoming` 上下文。两次产物 `run-xp0jsfy_`、`run-u1wchtfi`。[编译](evidence/compile.txt) 仅原 M4Game 三个 CS0169。

P15 合成档在真实 Campaign、P57 上运行。原代码保留完整编译，再以同一套镇志、名牌和地标方法配 [记录控件](Verify/Capture.cs) 测输入、文字、UV、坐标。覆盖先补遗和先首航、写锁重启重试、重复获奖、练习无奖、双影先领、灯会换景、跨席、缺图、视口剔除、释放；读取前后比对内存、主备档、待领文件的内容和文件修改时间。[实图检查](evidence/images.txt) 核双路帆 × 三态原渡口、两张导航掩码，交叠均 0 像素；预览为离线合成。未运行 Unity/Player、真人、双机或 P45 全包同版；三个视口几何及缺图回退为离线控件验证，实机字体、导入与点按待联测。非正式签收。

token 用量或压缩阈值不可读取，无法精确判断 90%。按独占范围在此交接。
