# J51 · 剑士全动作换装 · 2026-12-26 上海

**本包可交 J26。** J46 的剑士 578 个有效键全量分层，无法重构帧：**0**。见[发布图集实图](contacts.png)、[像素回读统计](verified.json)、[接入补丁](J51.patch)、[同帧选层](WornActions.cs)。仅写 `D:/dnf/.agents/plans/p4/next/J51/` 和 `.agents/tmp/p4-j51/`，分支 master；未改原候选、公共记录、共享工程、玩家档，未启 Unity 或 Player，未提交。

## 同底复现与合流

J23 五目录 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 经 J50 签出后，取 `.agents/tmp/p4-j50/run-6xsufltr/{release,development}/Project` 和同级 `j50-output.sha256`。核全量再复制到新目录。最终从头实跑 [check.py](check.py) 退出 0：`.agents/tmp/p4-j51/run-or8efuam/{release,development}/Project`，同级 `j51-input.sha256` / `j51-delta.sha256` / `j51-output.sha256`、`checks.log` / `run.log`。前次 `run-v2z8sob_` 的两版及对照图摘要相同。

| 副本 | J50 输入 | J51 输出 | 变更清单 |
|---|---|---|---|
| 发布 | 2,035 项 `4316587684c422682258060d4139e45200dd997776368cafa94378909d075610` | 2,069 项 `91d7834e3178e22f6d8919b26c0d3ccc7a4fa63d603ac2e9661335b1ee6fd00f` | [39 项](release.sha256) |
| 开发 | 2,046 项 `e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf` | 2,080 项 `a525d2ff61ea11a6a298a9f0e74634f0893b6d3491dfd6b2b7bf1f71ffc5b7aa` | [40 项](development.sha256) |

在工程根运行，Python 3.13 + Pillow 13、.NET 8、Unity 2022.3.62f3 的托管引用。第一条独立重建并验证双版，第二条仅供 J26 在新复制的 J50 项目执行，按原 J56 开发目录自动区分版本。

```powershell
python -B -X utf8 -u .agents/plans/p4/next/J51/check.py
python -B -X utf8 -u .agents/plans/p4/next/J51/install.py .agents/tmp/p4-j26/development/Project
```

已与 J52 对齐 **J50 → J51 → J52 → 其余变更**。不要合并覆盖整份 C#。J51 新加 `Features/j51/WornActions.cs`、`P4/j51/{town,battle}`，补丁改 `BattleHeroArt`、`WornBook`、`LayeredHeroSprites`、`WardrobeMirror`、`WardrobeLab`，开发版还换 `j56/lab/swordsman/index.json`。J52 兼容插入点 `WornBook.Prepare` 的 `if (clip == "idle")`、`LayeredHeroSprites` 的 `bool Hide()` 及 `WardrobeLab.DrawLab`；J52 的原向图和消隐由其包处理。J26 已有无冲突增量时可对 [install.py](install.py) 加 `--overlay`，会要求 J50 差分内文件与 J51 触点不变。回退弃用隔离树重复制 J50；不反向写档。

## 接线与验证

- [books.py](books.py)：镇内 296 = J53 斜站 6 + P08 移动 290（原槽 0…37、64…315，38…43 走 `idle`，其余空洞保留）；战斗 282 = J47 横斩 35 + P09 原生战斗 `combatIdle`、走跑、跳、伤、A/S/D 共 160 + P10 三渡 `cut` 24 和 `j14` 四招 63。分包读各自蒙版和色阶，剑、光、表情不染。P09 共用透明图按身体六索引或兵器单索引区分。原版 F1 横斩沿用 J50 独立前后光与空手技能提示。
- `WornBook` 保持 0…6 兼容，新增 7 残影、8 剑下光、9 剑尖光。每次一次性选全帧，换装和缺剑立即按新武器或 `none` 重选光与残影；`SortingGroup` 与 IMGUI 共用顺序。原 `BattleHeroPose`、`Motion.FrameAt`、`CrossingTick` 不改；战斗和试炼原生待机分流，镇上/名册、试穿、武器候选不放大战斗身形。三渡残影以同帧同袖同剑的 Alpha 制作，借风保留原独立层；P10 特效按 `(100,178)→(128,180)` 还原，保留 336×186 远端，围绕脚点镜像一次，剑尖光平移扣除头部遮挡。`cut/2/2` 暮铁长剑完全在身后，`2/6` 护手压两手，`2/7` 只露副握，沿用原稿并标开发镜复查。
- 玩家镜仍限五视角站街，开发/GM 同步实图支持逐帧、¼ 速、反向、藏武器、仅武器、主副握点；检查目录有 22 段、573 格，其中 572 格直指运行帧，横斩 520 ms 仅作手动终点。无旧合图索引。开发与发布各 172 个战役脚本联编，只有原 M4Game 三个未用字段警告；目录、调试符号及 676 / 669 个 GUID 反查通过。
- [Actions.cs](Actions.cs) 在 .NET 复用 J50 合成档与视图替身，使用实际战斗规则和选帧器。两版各 69,720 次剑士 GUI/Sprite 对照（578 × 四剑与空手 × 双袖 × 六色 × 双向，另加持帧与中断），召唤师原 J50 回归 9,360 次。装备候选、切预设、跨席位、重读、写拒绝、战中锁、缺图及隐藏通过。逐一对照 `TownMotion.Look` 296 槽；每版 1,392 次战斗绘制，双向三渡 6 次（含停 2/2/5 tick）、受击中断、切房、借风跳重试，X/A/S 的 249/128.5/343 ms 与四招共 6+14 个实际命中和持帧通过。开发逐格走完 573+96 格。
- [proof.py](proof.py)：两版新增图集一致；21,299 个源层/色号回填、2,832 个主副握柄及镜像、518 个镇内接触点检查，回填偏差 0 px；P10 独立合成双袖五手持双向 1,740 组 RGBA 完全相同。实看 16 张对照，图 SHA-256 `be414d33b6c504c52a276f054194ee0b3e04b78a969e542b6b210654df885698`。

**待同版**：J52 与城镇合流、Unity 导入/实机缩放和跨场景资源回收、试炼/终局与实体双机、真人观感均未验。新增镇内/战斗各 6 页按需加载，若都常驻，原始 RGBA 合计约 162.5 MiB，未测运行峰值。空手用原稿无武器握拳，未扩展新手型或炉阶饰纹。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占范围仅在此交接。
