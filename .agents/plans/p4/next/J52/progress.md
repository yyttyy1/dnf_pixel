# J52 · 召唤师全动作换装 · 2026-12-26 上海

**可交 J26**。[发布图集回填实图](contacts.png) · [RGBA 核对](pixels.json) · [合流入口](join.py) · [J52 独立差分安装](apply.py) · [J51 后 J25 + J52 的 C# 差分](J25-J52-on-J51.patch)。仅在 `D:/dnf/.agents/plans/p4/next/J52/` 和 `.agents/tmp/p4-j52/` 写入。`master@0ae590c`，工作区另有改动。未改原候选、共享工程、其他包、玩家档或公共记录，未启动 Unity / Player，未提交。

## J26 重放顺序

在 D:/dnf 用 Python 3.13 + Pillow 13。**先 J50，再 J51，再合入 J25，再装 J52**。从 `.agents/tmp/p4-j50/run-6xsufltr/development/Project` 复制五目录至以下全新私有路径，或直接复制已签的 `.agents/tmp/p4-j51/run-or8efuam/development/Project` 五目录后从第二条开始。后续再叠其他任务，勿用整份旧文件覆盖。开发版选 `--lab`，发布版改用对应 release 起点、去掉 `--lab`。

```powershell
python -B -X utf8 -u .agents/plans/p4/next/J51/install.py .agents/tmp/p4-j26/development/Project
python -B -X utf8 -u .agents/plans/p4/next/J52/join.py .agents/tmp/p4-j26/development/Project
python -B -X utf8 -u .agents/plans/p4/next/J52/apply.py .agents/tmp/p4-j26/development/Project --lab
```

`join.py` 以 J23 `0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22` 为共同祖先，取 J25 的 `.agents/tmp/p4-j25/candidate.sha256` `5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d` 和 `Project` 的实差，核对 [46 项](j25-on-j50.sha256)。解决 `M4Game / CampaignHud / TownAtlas / RosterHud / SummonArt / FinaleStage` 六处交叠，双职业保留换装，终局改为 `finalCaster.Draw(t.Caster, hero, finalHero, finalHeroShade, finalLayers, worn)`，伙伴轨迹取 J25，J50 发布外观快照与开发隔离保留。已组装过 J25 的树不再跑 join。合并 C# 差分仅供查阅/复核，已通过逆向 `git apply --no-index --reverse --check`，不含图集和 meta，**不要和安装器重复叠加**。回退弃用该隔离副本重复制，不反向改存档。

## 实跑与指纹

下表路径相对 `.agents/tmp/p4-j52/`，各子目录 `Project` 同级有 `j52-input.sha256`、`j52-delta.sha256`、`j52-output.sha256`、`checks.log`、`run.log`。J50 发布 `4316587684c422682258060d4139e45200dd997776368cafa94378909d075610`（2,035），开发 `e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf`（2,046），均逐项比对。双职合体直接取 J51 开发 `a525d2ff61ea11a6a298a9f0e74634f0893b6d3491dfd6b2b7bf1f71ffc5b7aa`（2,080），确认等于 J50 + J51 已签差分。

| 输入及路径 | J52 实差 | 输出五目录 SHA-256 |
|---|---|---|
| J50 发布 `run-6k4_tnsf/release` | [27 项](release.sha256) | 2,056 项 `8c414c74314242424c91d1195f724f596f4128cefeadb5b090dc0a24136dc940` |
| J50 开发 `run-cfbp84cl/development` | [28 项](development.sha256) | 2,067 项 `f792243622a9ef20eb5abdb08c7504012b3933e1d82fae52d2656d5eafd27b1d` |
| J50 开发 + J25 `run-xoh6kys1/development` | [28 项](joined.sha256) | 2,071 项 `f218a7f615936c5f0ace57de156691d4b08d67b5e7c63ed403d911a53673fbc7` |
| J51 开发 + J25 `run-3qeo7b4w/combo/development` | [28 项](combo.sha256) | 2,105 项 `4ba2c7e52259130372de2909340d41c07144af9a7b0825e0e00b728d631e5611` |

`.NET 8` + Unity 2022.3.62f3 托管引用，实跑按单版拆开验证，合体独立 `--combo`。以下从新目录重放基础三版及双职合体。`--project` 是安装后还没创建替身、合成档的全新测试目录入口。

```powershell
python -B -X utf8 -u .agents/plans/p4/next/J52/check.py
python -B -X utf8 -u .agents/plans/p4/next/J52/check.py --combo
```

- [pack.py](pack.py) 取 P11 双向 256 + P12 双向 120，沿用 J48 斜站、走跑 32、起停加减速和转向 64、J54 另四向站街，所有原方向只绘一次。六色只在肤色蒙版换色。J25 齐驱向前横指、回哨收掌、落羽上挑后第 36 拍下压、镇场下按后举掌，均从 P11 重新编排 60 拍，70 个取样复用既有姿势，无新增四招独立原画。移动施法保留上半身、掌杖、手令与遮挡，取 J38 左右原生双靴每 6 px 一相位，按净位移推进；只改视觉。六页 6,720 片，原始 RGBA 约 87.4 MiB，战斗/开发动作按需加载同一图集；未测 Unity 峰值。
- [SummonPose.cs](SummonPose.cs) 入场时一次订阅真实 `SummonSignal`，按 `RunId`、收据顺序、`Kind + Outcome` 和 `Age` 取样。格挡只取首个对应 `WardSequence`，精拦 30 / 普挡 24 拍封顶，剩余护阵按实龄恢复。伤害、命中和合击反馈不重启。J50 无只读蓄势接口，仅受理后播；合入 J25 才直接消费唯一 `HoldTicks`，1–35 取 `held-1`，第 36 拍按实际结果，取消不补帧。受击、离地、瞬移、倒地、重试、失焦和退房均覆盖原指令。星隙移第 5…11 拍整组消隐且不触发站姿回退，第 3…13 拍停挂件，双端固定门户。契灵、兔子和光点独立于杖，J48 已带兔时不重复叠。死亡回地面，地影始终按逻辑地面。
- [check.py](check.py) / [Stimulus.cs](Stimulus.cs) 实际战役脚本 173 / 173 / 175 / 176 份联编，仅 M4Game 旧三条 CS0169。开发检查符号和资源与发布隔离。双职组合 690 GUID，开发镜逐帧 573 + 542，含转身、前后帧、¼ 速、握点、仅武器、藏武器。玩家镜仍限五向站街。实际模拟与绘制替身对照：每版 J50 原剑士 5,280 / 召唤师 9,360 次；J52 额外 `(376−4 消隐+2,048 换步)×5 手持×6 色=72,600` 次，每帧逐层检查位置、槽位、无残杖。另实测基础 1,218 / J25 1,470 个状态时点，包含四招与缺宠拒绝、蓄势/早松/取消、护阵、两种跳跃、瞬移每个时点受击、空中落地受身、倒地、跑动回转、切席 A→B→A、重读、换预设和失败写档。开发镜消隐四格单独要求零绘制，其他格禁止缺身。
- [pixels.py](pixels.py) 对发布、基础开发与双职合体图集逐件比对，6,392 份 RGBA（含六肤）、1,488 个可见握点掌盖柄、2,048 组双靴回填一致。握点原图偏差 0 px；四杖切离最少仍有 46 / 48 / 44 / 48 个可见像素。对照图 SHA-256 `2de9bd0f37ec8f23ed1bf831609d2534f8165efd1951bc91cb0f16b1116e3793`。

待 J26：城镇增量同版、战役全路线与最终六阶段操作回放、实际导入和 GPU 缩放、脚滑观感、帧率及真人手感。没有把替身离线证据列为实机或双机验收。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占约定仅在本页交接。
