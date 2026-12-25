# T1 · 动作交付检查 v1

2026-12-25，D:/dnf。按 `docs/美术并行排期与提示词-v1.md` T1「自建正反小样，离线查帧序、透明边、脚底、握点、段内时长、原速/慢放与邻帧，适配只读 H0」制作。Python 3.13.2 + Pillow 13.0.0，约 10 分钟，使用本地已有工具，新增费用 0。夹具由 [fixtures.py](fixtures.py) 原创绘制，仅供质检。两个动作只使用本项目已有研究稿。工具验证完成；动作美术待审。

从工程根运行：

```powershell
python -X utf8 -B .agents/art/production-v1/T1/check.py verify
```

`verify` 同时复验下表四包，反例必须失败才算验过。另在内存把横斩首帧加 1 ms、末帧减 1 ms，验证虽然仍是 520 ms，段界与命中 250 ms 会报错。单独检查把 `verify` 换成 `good`、`bad`、`walk-v3`、`attack-v03` 或自定义清单路径。单包错误返回 1，警告或通过返回 0；无法解析输入时终端提示原因并非零退出。`python -B .agents/art/production-v1/T1/fixtures.py` 仅在需要复建两组夹具时使用。报告只写 `T1/reports/<包名>/`，自定义清单统一写 `reports/custom/`，新运行替换旧报告。

| 输入及结论 | 自动检查 | 原速 / 四倍慢放 / 邻帧 |
| --- | --- | --- |
| [正例](samples/good/manifest.json) · [通过](reports/good/report.json) | 128×128，4×110 ms | [440](reports/good/native.apng) / [1760](reports/good/slow.apng) / [叠图](reports/good/onion.png) |
| [反例](samples/bad/manifest.json) · [如期失败](reports/bad/report.json) | 末两姿互换，右侧触框，右脚抬离 4 px、支撑漂移 6.403 px，右手离柄 7 px，多停 20 ms。共 11 条诊断，含连带项 | [460](reports/bad/native.apng) / [1840](reports/bad/slow.apng) / [叠图](reports/bad/onion.png) |
| walk-v3 · [警告](reports/walk-v3/report.json) | 4×110 ms，0/440 原始 RGBA 一致；最大接触漂移 0.000022 px、握点差 0.002113 px。若静帧定格而根连续横移，单帧可滑 31.9 px | [440](reports/walk-v3/native.apng) / [1760](reports/walk-v3/slow.apng) / [叠图](reports/walk-v3/onion.png) |
| 188bedc 横斩 · [通过](reports/attack-v03/report.json) | 29 个播放姿势，段长 200/140/180 ms，命中 249 ms。接触漂移 0.000015 px，最大握点差 0.003131 px | [520](reports/attack-v03/native.apng) / [2080](reports/attack-v03/slow.apng) / [叠图](reports/attack-v03/onion.png) |

原速和慢放均为无底色 APNG，在逻辑画布逐张解码复核像素、停留毫秒与循环标志，播放器实际刷新率可能跳过短帧。循环走路首尾邻接，非循环横斩首末不接。叠图表头是播放序号、来源时间和停留时长；青色是上一帧、橙色是下一帧，绿圈为支撑点，黄圈与粉点分别为柄和手。原尺寸看图，横斩 210 ms、315–328 ms 主视刀身投影明显缩短，手与躯干叠合，须人工看动作读感。未复做 H3 遮挡、穿模或刀长检查。

## 数据来源与边界

- [sources.py](sources.py) 只读 `Config/{Animation,Skill,SkillSegment,SkillEvent}.csv`。按段序计算 `帧名数 × FrameMs × DurationScale`，活动事件按 `段起始 + At × 段长`。命中顿帧保留在报告，未加进名义回放；不涉及 120 Hz 规则、受击中断或真实手感。选姿数不会乘进配置时间。
- 以 `.agents/art/swordsman/2026-12-25/` 为基准：`horizontal-draw-v2/action/` 冻结版，照 `preview.py` 选帧，`frames/main/` 的 768×576 原图先查边，再整幅 BOX 降至固定 256×192。`rig-check.json` 左鞋离地时排除该脚，右脚用前掌。`draw-review-v3/readback/samples.json` 提供同一 `.blend` 指纹的主视坐标和命中标记。源 `attack.apng` 末尾另停 800 ms；490/520 原图相同，520 只验收势，回放到 520 结束。修订版 v04 不在本报告内。
- 走路用 `walk-v3/{frames.csv,samples.json,frames/,render/walk-000.png,render/walk-440.png}`，接触点分脚跟与前掌，以 `travel_preview_only_px` 恢复支撑点世界位置，只计一次。`127.6 / 440 × 110 = 31.9 px` 是静帧挂到连续根上的风险上限，与 `BattleSimulation.cs` 水平 `.29f` 一致，不是实际采样漂移。未验证纵深和城镇缩放。
- 依据 `.agents/art/pipelines/2026-12-23-3d-pose-to-pixel/` 生产章程及横斩试验阈值。规则仅检验带双手和支撑点的地面动作；以脚底投影而非全图最下方像素作判断。工具通过不代表画面可读、五件换装或 Unity 接入已验收。

## 清单约定（供 T2 只读）

固定入口 [samples/good/manifest.json](samples/good/manifest.json)、[samples/bad/manifest.json](samples/bad/manifest.json)。`action` 是动画或技能 ID；`source`、`license` 为来源和用途记录；`canvas` 是逻辑宽高，`ground_y` 是接地基准，`scale` 默认 1。`frames[]` 依播放顺序，`file` 相对清单，必须是独立 PNG；循环动作核对配置帧名与文件名，技能可分解成多姿势，按 `segment` 分段。`pose_id` 唯一，`source_ms` 取动作时间，`hold_ms` 为正整数且不得跨段，`event=hit` 或 `hitbox` 表示该帧起点触发。当前不支持半毫秒的选帧或命中对齐。

点坐标 `[x,y]` 左上为原点，右下为正。`contacts` 只填接地支点，同键连续出现视作同一段支撑。`hands`、`grips` 都要有 `L`、`R`。`root_offset` 为根的画面平移，`preview_x` 仅为排查滑步使用。接触期相对首点位移、接地点与地面纵差、手柄距离各允许 ≤1 逻辑 px；锚点附近 3×3 必须有可见像素，无法据此识别被遮住的部位。四边至少留 1 个完整透明逻辑像素。反例保留所有文件，T2 可在其独占目录复制造缺图用例。
