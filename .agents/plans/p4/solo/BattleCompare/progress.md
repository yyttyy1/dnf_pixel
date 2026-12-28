# 战斗剑士 · 实机比例与动作对照

2026-12-28 上海。`D:/dnf`，`master`。仅对现有 Windows Player 原帧做离线裁片和量测。脚本在本目录，所有结果都在 `.agents/tmp/p4-battlecompare/`；发布由龙负责。

```powershell
python -B -X utf8 .agents/plans/p4/solo/BattleCompare/compare.py
python -B -X utf8 .agents/plans/p4/solo/BattleCompare/compare.py .agents/tmp/p4-battlefilm/<take-目录>
```

第一条已执行，`baseline/measurements.json` SHA-256 `5f1ff9c1bf2353f06c97570325b7fad048030c4f5ee506d1d34b8735074e5d67`，已目检 `baseline/old-only.png`。同一套 `run-town02` 的 1280×720 实机原图：`p4-towncapture/town-6nhmljpq/day-A.png` 站街发顶到靴底 y=354–447（含首尾，94 px），`p4-fightfilm/take-cj0x5h70/frames.rgb` 战斗待机 #0 为 y=396–535（140 px）。不把剑尖、阴影计入。待机边缘按覆盖原图颜色核对，包含最外一行半覆盖像素。

旧实录无逐帧姿势表，按父本 J51 手、剑图块的逐像素投影反查了同一段无遮挡的追斩（#604、607、609、611、617、627）和破势（#631、637、647、649、651、664），分别与 1/4/8/11/15/23、0/5/12/15/18/28 槽匹配。旧版 13 帧手、剑独立匹配位置相差 0 px，靴底距脚线 0–1 px。技能时的发顶、靴底与裤装使用本套角色专有色采样；画面遮挡与发光会影响统计，必须同时目检。截图不能替代连贯动作和手感验收。

第二条等 BattleFilm 采集成功后运行。按 `age`、朝向、位置、动作和槽位匹配，保留镜头比例、脚点与真实转向；待机统一放大两倍，技能图原图一比一。输出仅在 `<take-目录>/` 同名临时子目录。尚未验证新版。

token 用量或压缩阈值不可读取，无法精确判断 90%。本组独占记录，项目交接由龙汇总。
