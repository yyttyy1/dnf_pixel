# M4 · 第三章干岸与汲能提示（2026-12-25 19:50 上海）

`D:/dnf`，`master` @ `ffbfc53`。独立视图候选已通过离线编译和回放，待公共汇合。写入仅本目录与 `.agents/tmp/m4-play-rift-cues/`。未改正式工程、上游、素材、数值、时钟、选稿或玩家存档；未开 Unity、未提交。按版本计划 §6 做破招与资源提示，未扩展规则。

## 汇合约定

`apply.py` 的 `install(scripts)` 传入私有 `Project/Assets/Scripts` 目录，校验独立源和真实路径后排他新建 `Adventure/RiftCues.cs`，不改公共脚本。仅接受 `.agents/tmp/m4-play-rift-cues/` 或 `.agents/tmp/m4-play-world-join/`，目录和 `Project` 之间可有一级 `run-*`。本组只实际写第一处。

由唯一汇合组在 `DnfPixel.Adventure.CombatSliceView` 持有 `new RiftCues(root)`。**每帧先 `rift.Draw(battle, stopped)`，再跑原本的敌人循环**。在通用 `view.Warning.enabled` 原条件后加 `&& !rift.ReplacesWarning(enemy)`，仅屏蔽当前帧实际接手的水环，仍画原敌人和其他预警。离开战斗调用 `rift.Clear()`，销毁父对象前调用 `rift.Dispose()`。无需传入事件、输入或时间。`Draw` 自动识别重试后的新敌人数组、非战斗状态和切章；暂停按当前快照重绘，时间条只读 `WarningProgress` / `StateProgress`。

- C3-03/04 绿条仅表示“干岸 · 仅免汲能”。A 上岸 Y≤458、B 下岸 Y≥548，取 `RiftBranch`、`RiftBankDepth` 和 `OnDryBank`。C3-01/02 无干岸。
- `rift_ebb/flood/reflux` 用锁定点及原半径，按脚底像素中心采样，裁可达区和干岸，沿用 `CombatSliceView.Position` 与 32 PPU。范围固定，进度显示在敌人上方，近远桩分别倒计时。槌和青闪用原视图的锁轴扫掠和近身椭圆，不另画圈，不裁干岸。青闪附“不可破”，可破长环用“汲能 · 可破”；`Staggered` 只提示“破绽 · 追击”，避免将半血硬直误报为玩家打断。不推断本次扣蓝金额或退款来源。

## 实跑与限制

工程根目录运行 `python -B -u .agents/plans/m4/play-rift-cues/check.py`。`check.py` 从 `m4-play-build/Project/Assets` 只读复制原 `Scripts/Combat/*.cs`、`Scripts/Adventure/CombatSliceView.cs` 和 `Data/CombatConfig.json` 至本组新副本。用 Unity 2022.3.62f3 自带 Roslyn、NetStandard 2.1 与真实 Core/Animation/TextRendering DLL 编译上述源码和视图；与本次无关的世界表字段类型、原视图的训练图集与 HeroIdle 用最小声明占位。再用 PowerShell 运行同版 Combat 和 RiftCues，`Sink.cs.in` 只替代原生显示对象、记录纹理写入和变换，坐标取自原 `Position`。`Replay.cs.in` 固定发送 120 Hz 命令，仅读取生成的事件、状态和像素；不写战斗状态。视图本身不调用 `Tick` 或出队。

[实跑输出与哈希](verification.txt)：01/02 汲能命中、格挡后独立扣蓝 65/64；03 双环同时显示，A/B 站上/下岸 MP=279/243 与 243/279；04 青闪破势失败退款 305、长环破势后硬直余 280，干/湿站位余 633/305 与 517/235。两岸含等号与湿侧 0.01 像素、2,841,788 个场地像素样本均通过。暂停连续重绘 150 次无变化或新增显示对象；施放中重试、战败重试、转 C1、重复清除与释放通过。未做实际接线、Unity 原生渲染、中文字体和 HUD 遮挡、真人可读性及性能验收。后续在汇合版实机确认。

token 用量或压缩阈值不可读取，无法精确判断 90%；由主会话统一交接。
