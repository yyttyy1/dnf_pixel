# P32 · v1.1 挑星与远岫 · 2026-12-26 上海

**C2 预制通过，未合正式版。** [¼ 速双招回放](review.gif) · [挑星逐帧](Lift.png) · [远岫逐帧](Arc.png) · [双向换装](contacts.png) · [432 拍实测](ticks.csv) · [发布版](release.txt) · [开发版](development.txt) · [像素验收](verified.json)。GIF 按实测拍数慢放，帧时四舍五入至 10 ms，段末留 450 ms 阅读；PNG 和 CSV 标注的是实测首见拍，ms 是原时钟，无二次顿帧。

## 增量及合入顺序

1. 仅在新副本核 [输入清单](inputs.sha256)。J23 `0be22486…77d22`、J25 `5ed7cac7…02a7d`，J51 `run-or8efuam` 发布 `91d7834e…fd00f`、开发 `a525d2ff…5b7aa`。先有 J50/J51 原图集和 P23 `SwordForms.patch`、`Runtime`、`SoloCore.patch`。P23 负责判定数值和时钟。本包不写技能规则、配置或存档。
2. [build.py](build.py) 按 [index.json](index.json) 的 `action/slot` 复用原人物与武器。挑星 22 键，取 P09 的 S 双手低压→上提，最低两格改用 P10 的三渡 3/6、3/5 以免长刃低于地面；远岫 25 键，取原道场 H7 同源 J47/J50 横扫，剑从身后到手前。`source` 为实际帧，`mount` 是已对齐双握的锚来源，`tips` 以实际装备为准。按 pixelcore 的整格、轮廓、姿势停留和运动起因检查，保留现有透明图集格式。四剑按 J51 原序，空手无剑、无光。脚点 (128,180)，32 PPU，朝左 x′=255−x。双袖、六肤色、手指遮挡绝不重烘。独立后弧取 J23 项目原创 `slash/skills.png` 对应第 2、5 行（零起），远岫水平展开；附加原创剑尖亮点依装备尖端逐格对位。仅增两页独立光，81 个裁片。旧风、残影和 F1 不继承。
3. [install_forms.py](install_forms.py) 只允许 P32 目录内新 `Project`。追加挑星到 `P4/j51/battle`、远岫到 `P4/j50/swordsman`，原层 ID 和帧号不变；开发版另附 J56 两段握点、翻面与层序检查。复制 `Runtime` 并接 `WornActions.Motion`、`BattleHeroArt.Draw`、`SwordPage.DrawSwordArena`、`FinalePose.DrawTrial`。战役试招按 1:1 保持脚线 y=213，走、站、普攻随装备；旧十招柜台独立。正式 C2 待 C1 同版重核目标文件、合入目录授权和图集指纹，由合流方适配。回退直接弃用新副本。
4. 调用 `DnfPixel.Adventure.SwordFormPose.TryFrame(skill,segment,progress,out int slot)` 成功后 `view.Draw(worn,skill,slot,face)`；适用于 P23 练习、战役、房主 `Room`、单人开核。时序为 `windup` 100/185 ms、`strike` 120 ms、`recovery` 180 ms；第 12/23 拍为 slot 8/11，命中冻结由规则给出。仅有道场总毫秒时可用 `TryYard(row,ageMs,out skill,out slot)`，退出返回 false。客机有 `FormId/FormSegment/FormProgress` 时可直接走 TryFrame，须由 C2 同版确认快照来源和装束。

## 复验

在 `D:/dnf`，Python 3.13 + Pillow、Node、.NET 8 与本机托管引用。第三条使用第二条首行新目录，下示为本次实跑目录。`replay.py` 用 P23 与 J51 已有隔离工具，将 J25 + P23 规则和 J51 视图装进私有测试夹具；旧城镇/终局显示冲突仅在夹具内取舍，不是全项目合流。启动的是 C# 控制台和绘制替身，未启 Unity 或 Player。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P32/build.py
python -B -X utf8 -u .agents/plans/p4/prep/P32/replay.py
python -B -X utf8 .agents/plans/p4/prep/P32/preview.py .agents/tmp/p4-prep-p32/run-sxz4xxgd
```

- 两版逐拍相同，47 键全部可见。每版双向近击/挥空各两招，432 次战斗与试招绘制，4 次命中及 12 次停帧，退出无遗留；双招单人六阶段开核分别 2111/2031 拍通关，命中仍为 12/23。开发镜剑士 620 步、召唤 96 步通过。编译仅原夹具/城镇未使用字段警告。
- 两版图集一致，按原格回读 376 个双握落柄点、188 个尖端及 47 个脚底；47×5×2×6×2 共 5,640 组合，2,820 对镜像逐像素一致，1,128 个空手组合还原旧无剑体。新增角色原画 0，无法重构帧 0。产物摘要见 [outputs.sha256](outputs.sha256)。
- 未验：C1 后正式候选、P13/P19 远征与客机实图、实体双机、Unity 真实渲染/性能和真人手感。独占 `D:/dnf/.agents/plans/p4/prep/P32/` 与 `.agents/tmp/p4-prep-p32/`；master@0ae590c，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%；按限定范围在本包交接。
