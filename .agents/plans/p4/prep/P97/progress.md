Handed over at min 50 of 20 (252 %), OVER BUDGET. Open: 6 (view-drawn not ticked; side-parts not ticked; limb-split not ticked; marks-hold not ticked; whole-px not ticked; floor not ticked).

# P97 · 引潮鹿与三契灵预警 / 2026-12-26 上海

**隔离预制完成，交 P95 合编。** [24 姿与分层](contact.png) · [三分之一速 APNG](motion.png) · [双岸与退场](banks.png) · [三宠预警](variants.png) · [合奏同场](ensemble.png)。首行是 pixelcore 在任务中断、恢复后对离线拼图给出的计时记录，六项工具勾选未做；实际项目检查见下。图片读取了实装图集与战斗取样，展示底、J52 首个动作帧和对照角色只用于检查尺寸及遮挡，不是 Unity 录屏。

范围 `D:/dnf`，`master@0ae590c`。只写本包和 `.agents/tmp/p4-prep-p97/`，共享工作区有其他改动，无 Git 提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按 [并行通则](../parallel.md) 以本页交接。

## 资产与接入

- [设计](DECISIONS.md) · [原创鹿笔触与关节](source/deer.py) · [原创水面和反馈](source/water.mjs) · [帧索引](atlas.json)。输入是本项目 [召唤规格](../summon.md)、J30/J52、P60 的脚点和铜铃约定、P95/96/99 规则。用 pixelcore 角色读形与 pixelfx 画笔，未取外部角色、贴图、示例特效或原作动作。自主预制定稿，不记录为用户选稿。
- [鹿](art/hart.png) 512×192，8 列，格 64²，脚点左上计 (32,56)，64/3 PPU，右向。远腿、尾及角 [far](art/far.png) → 近身 [near](art/near.png) → 悬珠 [string](art/string.png) 逐格合成。战场只需 [蹄滩](art/ford.png) → hart → [前水花](art/crest.png)。0–7 待机，8–11 留印，12–17 踏浪，18–23 退潮。首次落印 36 拍；合格位移 48–480，二按主浪 18 拍，随后回响 18 拍；360 拍超时在原岸消退。主人重合时鹿侧移让出手部，水线端点固定。
- [预警水线](art/line.png) 格 96²，32 PPU，(48,48)，80 px 直段只沿长度轴缩放，两头保持 42 / 16 px 半径。无效为断线加叉，预备青色主边、金色窄虚边；主浪当拍亮整线，随后收为回响窄线。鹿的踏步是表现，不逐帧造成命中。[三宠](art/chorus.png) 格 64²，按火狐、铃鸮、矿甲犰取 8×宠物序号+0…7；[线框](art/edge.png) 格 128×16，(64,8)，120 px 拉伸段。火狐移出轨道、铃鸮锁点、矿甲犰缺口锁定各由虚变实。缺口越界时剪开外框，命中或取消当拍清空。
- P80 隔离副本 → P99 → P95 → [wire.py](wire.py) `apply(project)` → P98。例：`python -B -X utf8 .agents/plans/p4/prep/P97/wire.py .agents/tmp/p4-prep-p95/独立副本/Project`。需要无冻结清单的独立副本；检查原代码、链接、像素导入和冲突后写入 [18 项](delta.sha256)。`Adventure/SummonArt.cs` 原图层后追加 32 层，直接从 [TideVisual.cs](Runtime/TideVisual.cs) 采样和 [TideArt.cs](Runtime/TideArt.cs) 绘制，不推进战斗。6 个运行页在 `Resources/P4/p97`；P98 HUD 可取 hart 0 和 chorus 3、11、19。回退从前置另建副本，跳过 P97 和依赖它的展示接线，不改档。

## 复验

`python -B -X utf8 .agents/plans/p4/prep/P97/check.py`，Python 3.13、Pillow 13、微软雅黑、Node 24、.NET 8、项目 G08 离线编译入口和本机托管引用。默认基线 `.agents/tmp/p4-prep-p80/build-ad63cws_/`；同一份冻结目录可用 `--source 路径` 指定。脚本只在个人临时区生成独立副本，逐图重绘并比对，未传 `--record` 时只检查包内证据。源图可分别跑 `python -B .agents/plans/p4/prep/P97/source/deer.py` 和 `node .agents/plans/p4/prep/P97/source/water.mjs` 重绘。

- [299 项输入](inputs.sha256) 已复核，J30 清单 `ca5f03dd…765c`，P80 清单 `db4641b2…24f0`。实际目录 `.agents/tmp/p4-prep-p97/ford-xaf_b1b0/Project`。C# 9 联编通过，仅 M4Game 原有 3 个 CS0169。实测 P80 + P99 + P95 + P97，未含 P94、P98，追加两包由 P95 合编确认。
- [C# 12,473 项检查](checks.txt) · [回读参数](samples.json)。1,400 次重复采样一致；三宠与鹿同场峰值 25/32，170 拍采样与不采样的血蓝、CD、伤害和事件相同。左右、斜线、纵向、47/48/480/481 边界、无目标、超时、失宠清空由上游状态驱动，覆盖受击、重试、锁点与缺口越界。旧锚点及重复安装拒绝。
- [图证脚本](proof.py) 实查 208 格透明边界、鹿 24 格分层逐字节重合、8 格待机双蹄落点、24/24 三宠反馈、221,184 个胶囊源像素中心。看图修正角尖与波纹边缘、远腿明暗、退潮抖点、过长虚线与矿晶遮头。[证据](evidence.sha256) SHA-256 `ea3792d67d0d0a49f04f609676931a0bd4b308fcac962e28790aefeb8e217b71`。

未启动 Unity / Player；实际 GPU 旋转取整的接缝、敌方预警叠色、真人试玩、实体双机与发布验收待对应版本核实。此交付不授予正式技能或护石权限。
