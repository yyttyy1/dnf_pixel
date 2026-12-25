# T2-delta v01 · 候选差异核验

2026-12-25，`D:/dnf`，`master` / `ffbfc53` 工作树。任务：按 `docs/美术并行排期与提示词-v1.md` T2，只读检查 8 个候选包新增的 ID、尺寸、方向、锚点和跨包引用。输入见 [机器清单](report.json) 的 `inputSha256`。本地 Python + Pillow，单次约 4–8 秒，未安装或付费。结果与缺口见 [progress.md](progress.md)。

在项目根目录执行：

```powershell
python -B .agents/art/production-v1/T2-delta/check.py --strict
python -B .agents/art/production-v1/T2-delta/check.py --strict --write
python -B .agents/art/production-v1/T2-delta/check.py --sample missing
python -B .agents/art/production-v1/T2-delta/check.py --sample case
```

默认只读。`--write` 仅写本目录 `report.json`。回归退出 1，输入不可读或结构不兼容退出 2；`--strict` 额外将过期合成引用等复核项计为失败。两个反例只在内存中指定错误路径，应分别报 `MISSING_PNG` 与 `CASE_MISMATCH`，退出 1。严格模式只针对这批候选；正式工程缺图由原 T2 跟踪。

- `runpy` 加载 `../T2/audit.py` 的 `Audit.image`、`unique`、哈希与基线，不调用旧入口。只读取原报告、相关表、战斗脚本、两张已绑定底图的指纹，并探测本批相关的同名文件。`live.missingAtT2` 保留旧报告的正式缺口；`draftOnly` 单放 M4 草案。`sameNameFilesNow` 即使出现新文件也要复核绑定。
- `report.root` 相对工程根；`files` 及各包的 PNG 名相对 `report.root`，`inputSha256` 和跨包指纹路径相对工程根。`files` 含尺寸、非透明像素包围框和文件 SHA-256。默认要求四边留白；仅品质框和整屏分层允许触边，合成底图必须全不透明。界面件按 U1.1 源尺寸检查；I1 空位和物品左上偏移 `(4,4)`，I2 居中，无人物朝向。
- `actors[EnemyId]` 保存统一朝向、地锚、投影及动作各帧。`actionClips` 把 `EnemyAttack.Id` 对应到动作，E1 三段分列；E2 一条时间轴；E3 分阶段。`F3.clips` 另列每格图集矩形与锚点，右向预警和左向本体分别镜像。坐标原点左上，包围框右下开区间，镜像锚点 `w−x`。五种地表判定在像素中心逐格复查，计算依据 `BattleSimulation.ResolveCharge/ResolveArea`，不推断 Unity 实际播放。
- `scenes` 把路线图例对应到地区和房间；S1 布景分配取其 README，`trial_2` 为普通推进。S2 的 `base` 仅供校验，`available`/`used` 才是两个候选游戏状态。按图层次序重新合成并逐像素检查。`crossInputs` 核对各包留存的指纹；F3 如有 v02 取其输入输出，`supersededF3` 留存旧记录。`F3sceneRecheck` 为上游的重合成观测值。`sourceEvidence` 只索引许可或原创说明，未经主会话确认发布用途。
