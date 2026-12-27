# J40 · 暮铃镇章饰｜2026-12-26 上海

独立包完成，交 J43。基线 `.agents/tmp/p4-j16/Project`，`built-input.sha256` 摘要 `f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60`。根工程、J16、共享表和玩家档均未写入。

[全镇原寸](preview/full-resolution-overlay.png) · [总览图例定位](preview/overview.png) · [普通](preview/matrix-standard.png) / [桥](preview/matrix-bridge.png) / [钟](preview/matrix-clock.png)各八路 · [交班后补遗](preview/delayed-addendum.png) · [磨石到合纹](preview/south-ring.png)

## 合入隔离副本

在项目根运行 `python -B .agents/plans/p4/next/J40/apply.py .agents/tmp/p4-j43/Project`。只对新建的私有副本执行一次；编译前还需 J42 提供 `WorldDriver.SouthRingOpen`。脚本增加 [TownDecorations.cs](Assets/Campaign/Runtime/Adventure/TownDecorations.cs)、[图集](Assets/Resources/TownV02/chapter_decor.bytes) 和固定 GUID 的 meta，给 `TownCanvas.Draw`、`Overview` 的 `DrawLandmarks` 前各加一次绘制，并在 `Dispose` 释放纹理。顺序：原设施 → J40 → J09 → J42 的 P01 光、P02 标 → 居民与角色。纹理缺失或尺寸错仅警告一次并略过章饰。回退时另建未打此补丁的副本，保留 J42；无存档回退项。

每次重画从已提交的 `game.P`、`game.Rumors` 和 `game.Ended` 读取。旧 `TownVisualState` 继续处理桥、钟、旅馆和灯；章饰不改修复、碰撞、传闻与消耗。

| 帧 | 何时出现 | 单一选择 |
|---|---|---|
| 0–2 | `c1_q05_chapter_close` 已付 | `unselected` 鞋印、`bridge` 绳梯、`clock` 双铃 |
| 3–4 | `c2_q05_close` 已付且 `FirstCopper` | `choice:C2-A/B` 风叶 / 泵轮 |
| 5–6 | `c3_q05_close` 已付且 `RiverOpen` | `choice:C3-A/B` 右高帆 / 左高帆 |
| 7–8 | `c4_q05_close` 已付且 `MountainGate` | `choice:C4-A/B` 上缺口 / 下月牙 |
| 9–11 | `game.Ended` | 读 J09 的 `EndingTitle`，留门油灯、灯下交班加梨、满座加四凳 |
| 12–14 | 初见 / 第三章交付 / J42 可用 | 磨石 / 露铜 / 合纹；可用条件由 J42 独占 |

## 离线结果与复跑

- `python -B .agents/plans/p4/next/J40/Checks/check.py`：J16 清单内 173 个所需输入逐项核验，私有副本 .NET 8 / C# 9 联编，0 错、3 个 J16 原有 `M4Game` 未使用字段警告。合成进度实调修复、扣料、写锁失败和释放后重新提交；24 组合、四章击杀待交付、分支冲突、只读、换席读回、四次晚补及三桌景通过。仅用 J42 资格属性的等价夹具，未跑整套切图。
- `python -B .agents/plans/p4/next/J40/Checks/art.py`：15 帧逐像素还原、ORA 默认合成、24 幅差异、4 张 P02 原图及 P01 两个循环共 40 帧阵心净空通过。与 J16 原七层、J09 九层、六人 64×82 含头顶框、12 旧站各 17×17 中心框均零交叠。双掩码阵面各 1885/1885 可走，出生至南街折线与返程点通过。
- 重出图稿：`python -B .agents/plans/p4/next/J40/source/build.py`，需 Python 3.13、Pillow 13、微软雅黑和同版 J16 / P01 / P02。见[制图记录](DECISIONS.md)及[输出指纹](outputs.sha256)。

未启动 Unity、Player 或真人试玩，未跑 Pixelcore 整景检查。J43 复核 J23/J39–42 实物合流、缺图、指南标签避让、通路、动态遮挡与两职业往返；J26 重验最终候选。上下文实际用量与压缩阈值不可读。
