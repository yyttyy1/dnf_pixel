# P84 · 百工灯会合流预制 · 2026-12-26 上海

`D:/dnf`，master@0ae590c。交 P88：在已做 `P88/join.py` 的 `common(project, 14)` 或 `common(project, 13)` → `bump(project, 13, 14)` 的私有副本调用 `runpy.run_path(str(prep/'P84/join.py'))['apply'](project)`。已实测 J30 与 P80 两个输入，均交 **74 个路径**。也支持公共层已设为 15 的后续组装。仅写 P84 和 `.agents/tmp/p4-prep-p84/`，无 Git 提交、真实档、发布或正式 V14 签收。

## 接线

[join.py](join.py) 核对 J44 的单人摆渡条件、P56 注册钩子、P57 三处同版与 P72 航灯后，在临时副本调用原 P46（含 P47）、P45（含 P62 节装及 P63 花灯）、P68；先核所有锚点、导入模板、音效 ID、碰撞，再写调用方。P56 的巡灯说明新增“本场用基础招式，原装配保留”。P80 的 `SummonPact` 需要去回回调，P47 只用节庆基础动作，故创建独立契约时传入空装备和两个空回调。旧构造保留原调用。遇到陌生构造、缺少前置、末段声音锚点漂移或重复安装即停。

镇内读公告只预选首台，P56 唯一摆渡牌仍能改选。`LanternVisit` 负责 P46/47 两战与 P68 逐拍音效，举灯经 P45 → P57 原角色一次解锁；切景与换装单独确认。`TownCanvas` 在章饰、补遗及 P72 既有航灯后画 P63，再画居民。P90 可在 `LanternBoard.cs` 的 `if (!f.Begin()) { CloseSite(); return true; }` 后接首次发现。

## 复验

在工程根运行，依赖本机 .NET 8、J30 离线编译引用和回放夹具、Python 及 Pillow。每次在 P84 私有区重建。核 [64 项依赖](inputs.sha256) `efe8449c…5998b` 及相应候选清单和各个选取文件；[检查器](check.py) 最后复核整份选取树、74 项变更、运行日志与轨迹。两次实跑均一致。故意破坏末段音效锚点、再次安装均被拒，比较副本前后字节无差异。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P84/check.py
python -B -X utf8 .agents/plans/p4/prep/P84/check.py --source .agents/tmp/p4-prep-p80/build-ad63cws_/Project
```

- J30 `ca5f03dd…fa765c` 取 695 项。`join-pbc9xgd5`：[241 源编译](evidence/j30/compile.txt)、[增量](evidence/j30/changes.sha256)、[172 源回放](evidence/j30/compiled.sha256)、[1,984 项断言](evidence/j30/rules.txt)、[十二局](evidence/j30/routes.csv)。两职 × 铜叶/纸鸢先 × 守住/追回/开罩，8 场跳过夜航、4 场带 V13 旧航灯；旧灯取 P57 合成首航纪念，验证 P72 回调和图层位置。按未修/桥/钟三路 × 三尾页 × 三景 × 双职共 54 组检查灯、街景及经济状态。主线救人及三处补遗分别在巡灯后、巡灯前实走；先补遗额外一局静音，守住结果与有声局一致。六居民各 24 帧查脚点、相位、点击及头像；工坊、南门与南街阵可达。缺战斗图留埠，补图再上船，撤回无奖；缺灯饰、缺节装、节装错尺寸降级。举灯写锁期间连续重载两次、禁止冒领、同局重试与去重，另验选景失败、取消、重读及角色隔离。旧夹具把召唤师放在默认剑士席会被迁档拒绝，现用实际名册创建独立角色。
- P80 `db4641b2…cd24f0` 取 765 项。`join-uzy70nra`：[270 源编译](evidence/p80/compile.txt)、[增量](evidence/p80/changes.sha256)、[77 源回放](evidence/p80/compiled.sha256)、[音效复验](evidence/p80/rules.txt)、[583 条事件](evidence/p80/events.csv)。换阵版巡灯两职 12 场 × 总静音/仅关音效/无设备/无回调，71,624 个状态与提示一致，12 声全触发；事件逐行与 P68 一致。另查同拍抢回、停手失败、重试、撤回、缺音、静音、失焦，无真实设备。该路径只复跑战斗与声音，公告栏和写档实测见 J30 路径。

两个编译均只余 `M4Game` 原三项 CS0169。录制边界见 [replay.py](replay.py)、[联动用例](Combined.cs.in)：输入、存档、绘制调用及播放请求为离线记录，人物出战绘制只编译。未跑 P83 真实夜航、P85 双影、P90 手记、可选 Mod、Unity/Player、真人、实体双机或正式同版验收。后续由 P88 在完整累计副本复核冲突，正式接入按 V13 冻结 → V14-Join → V14。

回退丢弃接线副本，保留新版档，用旧版和对应完整迁前档的独立副本；实际核了 V13 迁前航灯和无纪念跳版两类副本可读、旧装默认，V14 在位降级拒绝。未启动旧版实体程序。token 用量或压缩阈值不可读取，无法精确判断 90%；按独占区在此交接。
