# P05 · 逆潮裂谷　2026-12-26 上海

已交独立美术包，供 P07 挂接。只写 `.agents/plans/p4/prep/P05/` 与 `.agents/tmp/p4-prep-p05/`。基线为 `.agents/tmp/p4-j16/Project/`（只读）；根工程 master @ 0ae590c。未改战斗、技能、HUD、工程或存档，未启动 Unity / Player，未提交。试摆、切片和事件合同已核，实际运行时挂接、暂停、重试及真人视读留待合流验。

[原尺寸九格试摆](proof.png) · [下岸与技能栏试摆](shore.png) · [透明图集](Resources/P4/chapterfx/rift.png) · [帧与事件数据](Resources/P4/chapterfx/rift.json) · [原创源码](engine/src/fx/dnf/)

## 接入对照

仅提取 `Resources/P4/chapterfx/rift.png` 和 `rift.json`，与 P07 约定键 `P4/chapterfx/rift`。PNG 为 1920×1456 真透明 RGBA，6 列 7 行，每格 320×208；32 PPU、Point、Clamp、NPOT None、无压缩、无 mip。J16 的 `Assets/Editor/PixelArtTextureImporter.cs` 已覆盖 `Assets/Resources/P4/`。从左上第 0 格逐行，Unity 取 `Rect(i%6*320,1456-(i/6+1)*208,320,208)`（整除），左上锚点 `(160,200)` 换成归一化 `(0.5,8/208)`。按 `floor(ageMs*fps/1000)` 选帧，越过 `count` 清空。帧表另附 `frameStartMs`，30 fps 不作 33ms 累加。单次播放，战斗时钟暂停，同房重试换数组也须清掉。

| 招式 / 事件 | 帧段 | 锚点和时机 |
|---|---|---|
| `rift_siphon` 浅滩 `rift_ebb`、深滩 `rift_flood`；司闸 `rift_reflux` 造成实际抽能 | `rill_draw` 0–11，25 fps / 480 ms | `MpDrained` 且 `Damage>0`，玩家被推开后的 `event.X,Y`，不追踪。紫流卷起蓝珠。汲能上限 36 / 48 / 70，未扣蓝不画。|
| `rift_warden` 截潮突槌 `rift_hammer` | `brine_ram` 12–20，30 fps / 300 ms | `EnemyAttack` 后随 source 脚底及锁轴方向，三股尾水接背鳍。800 ms 预警后冲 300 ms，刹停交给 J12。|
| `rift_lockmaster` 拍浪 / 二相飞扑 `rift_flash` | `pearl_cut` 21–26，30 fps / 200 ms | `EnemyAttack` 后随 source 脚底，前臂向前甩浪。370 / 680 ms 预警后出掌，70 ms 主动帧 + 130 ms 离掌飞沫；二相旧目标脚点仍由 J12 处理。这是动作，不宣称命中，扑空也有出掌。|
| `rift_lockmaster` 回流闭闸 `rift_reflux` 反噬 | `lock_reverse` 27–41，25 fps / 600 ms | **仅** `Interrupted` 且 `Detail=rift_rebound`，source 为 `player`，target `c3-04-boss`，`event.X,Y` 是司闸脚点。闸齿断开，青绿水弧倒卷。开窗 2350 ms，满蓝也播。|

两段 `source` 原图朝右，`Facing<0` 镜像；beast3 身体原图朝左，`Facing>0` 镜像。`point` 两段不依赖朝向。建议排序 0，低于 J12 水域 1、普通预警 2、引导 5、角色 `3*Y+1/2`、水花 1840、边线和读条。原水花、角色本身的珠光、地面圈与头顶文字无需重做。

`rift_reflux` 预警共 1460 ms，普通绕背 990 ms 锁、二相潮印 760 ms 锁。锁定、罩住、短暂离圈、`EnemyAttack` 或 `Staggered` 都不能代替反噬事件。圈未罩住或折返按实际结果处理：扑空只有原落点水花，实际扣蓝才抽能；普通破势、跨相不碎闸。真正反噬是主动阶段结算时独立发出，**不能因为没有扣 MP 就推断反噬**。依据 J16 的 `RiftBattle.cs`、`EnemyBrain.cs`、`RiftCues.cs`、`TideHud.cs`、`EnemyPose.cs`、`CampaignHud.cs`、`Config/Campaign/{EnemyAttacks,RiftRules,ChapterSpawns}.csv`。

## 复验

根目录依次执行（Node、Python + Pillow、Windows 微软雅黑）：

```powershell
python -B .agents/plans/p4/prep/P05/bake.py
python -B .agents/plans/p4/prep/P05/preview.py
python -B .agents/plans/p4/prep/P05/verify.py
```

`bake.py` 复制项目 pixelfx 到私有临时目录，渲染、检查后去掉四个全透明结束格再原像素重排。只参考项目 `water/water-jet` 与 `water/whirlpool` 的水流节奏；笔触、闸齿和运动轨迹为新绘。三轮看图：核轮廓和走向 → 修浮点步进引起的尾帧亮点 → 在地图上外移抽能弧、加深背光边。pixelfx 检查 4 pass / 0 fail / 0 warnings。

`preview.py` 从 J16 读原地图、beast3、hero/base 和 J12 的 `rift-surge`，离线摆位；预警、头顶文字及 HUD 按源码几何与颜色近似重绘，省略阴影，非实机截图或游戏回放。`verify.py` 对照战役表、事件源码与图集，从 Unity 底边坐标反切 42 个不同可见帧，全部逐字节匹配原 RGBA，无空格或越界。按脚点最前沿 582、投影 720/672、技能栏 y=634 算，抽能 / 突槌 / 出掌 / 反噬分别至少余 34 / 19 / 21 / 69 px。

```text
SHA256 rift.png  f242c0c7f291731638076cd3f21fa58757bb2812a300be950209f9a22ed39a65
SHA256 rift.json 9865da347e22ce05fdb9813af41848689dad4271d1c00f93468db40862251676
```

token 用量或压缩阈值不可读取，无法精确判断 90%。阶段记录限本包，统一交接由龙负责。
