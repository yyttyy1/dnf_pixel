# T2 · 图像引用离线核验 v1

2026-12-25，`D:/dnf`，`master` / `ffbfc53` + 并行包。按 `docs/美术并行排期与提示词-v1.md` T2：核对资源链和交付清单，区分同名 PNG、运行时回退、研究图和未接入草案。使用现成 Python 3.13、Pillow、Node 24，未安装软件、未付费，单次复核约 2 秒。只写 T2；状态：工具反例通过，正式资源待补，严格模式未通过。

```powershell
python -B .agents/art/production-v1/T2/audit.py
python -B .agents/art/production-v1/T2/audit.py --write
python -B .agents/art/production-v1/T2/audit.py --strict
python -B .agents/art/production-v1/T2/audit.py --sample missing
```

默认仅打印摘要和新增问题；`--write` 刷新本包 [report.json](report.json)。默认回归、反例断言失败退出 1，输入异常退出 2。`--strict` 对已知缺口、草案和待复核组也退出 1。`--sample` 只读 T1 的 `samples/{good,bad}/manifest.json`，单跑一个用例；`missing` 在内存将 good 第 2 帧改为 `frames/missing.png`，应返回 1 和 `MISSING_PNG`。其余 `case`、`duplicate`、`license` 也基于 good 的内存副本，依次应检出目录大小写、重复姿势 ID、许可缺失。`bad` 第一张右侧触边，`good` 退出 0。样例不计入交付图统计。

## 检查边界

- [links.mjs](links.mjs) 调用 `.agents/plans/m4/content-node/` 的 `readProject/loadTables/validate`，正式表及内存追加 `skill-drafts/*.draft.csv` 各跑一次。`node.live` 保存正式引用报告，`node.draft` 只列新增差异，行号按追加后表计。上游负责 ID、外键、敌招归属、配方与产物；`gatebreaker_edge` 无来源另见 `node.live.issues`，未重算为美术问题。M4 `validator/validate_m4.py` 只调用 `validate()`，不调用落盘 CLI；其成长、权益结果单列。未并入其他未定装备或地区草案。
- `frames` 从技能段关联动画，再分 `paths`（Assets 同名）、`study`（T1 `sources.py` 只读 H4 与冻结 H0 `188bedc`，按段归集）、`runtime`（DuskTown 场景与 Hero 预制体 GUID 反查，`CombatSliceView.cs` 静态回退）。研究动画按原尺寸和清单倍率读图，不改时间轴。敌人、招式和物品表暂无图像字段，`enemies`、`items` 只给 `Assets/Art` 下同名候选和 `outputOf` 复用关系，未命名替代稿需显式交清单；无候选不代表场上不可见。
- `town` 以 `M3TownGame.cs` 的状态层及启用表达式、`DuskTown.unity` 的 GUID、`BuildDuskTown.cs` 的路径顺序交叉核对；M3 原图哈希来自 `.agents/art/maps/2026-12-25-dusk-town-m3/provenance.json`。另查 `production-a/assembly/runtime-manifest.json` 对应 8 张待审图，核对文件和解码 RGBA 哈希。未做几何、遮挡、运行时或 Unity 导入验收。
- `images` 核对每级目录大小写、格式、画布、Alpha 和非空包围框（右、下为开区间）。透明层四边要求至少 1 px 全透明；背景单查不透明性。`duplicates` 按尺寸和解码 RGBA 比较 Assets 图片，复用像素不等于 ID 冲突，不直接判错。`records` 区分来源记录、显式许可字段与仅研究用途，不推断授权。未覆盖所有自由文本或仓库外证明。
- [baseline.json](baseline.json) 锁定当前缺口的具体 ID，`existing` 是旧问题，`draft` 指草案占位，`review` 指需复核的证据组；新缺图、重名、错大小写、损坏、GUID 或清单不符等为 `regression`。旧镇底图与旧木桩两项已知边界单列。修复后由主会话审查并移除对应基线；不要以更新基线消除告警。源码结构和资源命名改变时需复核静态适配器。
