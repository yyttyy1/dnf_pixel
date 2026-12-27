# P83 · 雾渡夜航 V13-Join · 2026-12-26 上海

D:/dnf `master@0ae590c`。隔离合流通过，P88 已收到入口。只写本目录及 `.agents/tmp/p4-prep-p83/`，未提交。V12 和 V13 均为开发副本，未作正式版本签收。

## 接入

从完整、未冻结的 J30 独立 `Project` 依序调用 `P80/join.py:apply(project)` → `P88/join.py:common(project,13)` → [install.py:apply(project)](install.py)，Python `runpy.run_path` 均可。前两层已有时只执行 `python -B -X utf8 .agents/plans/p4/prep/P83/install.py --project <私有副本/Project>`，返回或输出本次 89 项。后续升版由 P88 改公共层，勿重装。安装器复用 `P88.Changes` 的私有区与冻结保护、唯一锚点检查；P42/67 限定目录的原安装器未改动。音效挂接后的 `MistRooms/MistVisit` 逐字匹配 P67 验证清单；保留 P70 和后续音效分支。P43/44 的视图修改在同一临时副本合并后再写。实测最后阶段音效 meta 碰撞、重复安装均拒绝且工程摘要不变。

- P80 提供 P39/40 六选三。P88 收拢 P56/57/72，含 J44 组队拒绝和 `HuntPending` 兼容。P42 的 `M4Game.RegisterMist` 注册唯一 `FerryBoard.Mist`，`DrawStage` 优先渲染首战或艄公。`MistVisit.Step` 经 `InputRouter` 接地图、试灯、按槽指令和 `MistRecord`，P43/44 实际战斗均用独立房间。P61 的地图九格、两路脚点掩码与 P67 的 21 个音源随安装检查。P57 按席只落一项纪念，P72 读它显示插页和渡口航灯，未改 `ferry_pier`。
- [输入](inputs.sha256) 以 `.agents/` 为根，[48 项源](sources.sha256) 以 `prep/` 为根，[变更](changes.sha256) 以新 `Project/` 为根。[证据摘要](evidence.sha256) 相对本次 `.agents/tmp/p4-prep-p83/sail-zpnisi_5/`。J30 清单 `ca5f03dd…765c` → P80 2365 项 `db4641b2…24f0` → P88 公共层 2391 项 `4034611e…8e41` → 夜航 2477 项 `a6084b082695c98c80f6f0469a563e377a4b7875135dc3215b4db8c037012643`。

## 复验与回退

根目录执行 `python -B -X utf8 .agents/plans/p4/prep/P83/check.py`，使用本机 Python/Pillow、Git、.NET 8、项目离线引用和 P78 锁定输入；完整 J30 复制为 P78 全清单校验所需。`--project <已接夜航 v13 副本/Project>` 为只读复编及重放，不执行安装、碰撞与 V12 回退。Windows C# 9 未改动运行时 269 源、.NET 8 回放 272 源、退版 247 源均通过，只有 M4Game 旧 CS0169 三处。

- [16 组](matrix.csv)及[结果](results.txt)：剑士/召唤师 × 缆桥/苇滩 × 原配/补学换招 × 用/不用信号。8 个合成角色各走两路。旧配不学新招，新配经技能页二次确认，首战两招都实测进入冷却，首领战共 73 次新招起冷却。获胜轮首战 32,780 拍、两相首领 135,595 拍，均以 100 HP 收尾，手按信号 91 次生效，未按组 0 次。停手败北后换房重试，不注入战果。
- [回放驱动](Verify/Replay.cs) 另测未修/桥/钟、五门和返镇连通、长按开牌与返埠、加载中断和缺图回镇、暂停撤回、登船前取消、返回清房和复开。首胜分别锁请求写入或主档写入；后者还经重开战役拒绝切席与锁中领取。解锁重试后，8 席航灯各响一次，换路再胜不响，跨席不显示。去掉唯一雾帆键后档案编码逐字相同。请求文件本身无法建立时仅保证本进程原地重试。
- 退版须保留新版档，换回接线前 P80 副本，并使用 `<档目录>.before-v13-<GUID>` 的完整独立副本。[V12 专用驱动](Verify/Rollback.cs) 实际用旧源重读 8 份迁前副本，名册、完整档案和三槽均匹配，V13 档目录所有文件内容不变。
- 回放替换物理键盘、Unity 纹理和绘制边界；实际经过世界输入、摆渡牌注册、战斗、逻辑混音、P72 阅读状态与磁盘存档。未运行 Unity/Player、真实档、实体联机、真人手感、画面遮挡、音频设备或发布验收。正式依赖按 `journey/future/links.csv`。token 用量或压缩阈值不可读取，无法精确判断 90%；交接限本包。
