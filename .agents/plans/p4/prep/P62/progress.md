# P62 · 青棠提盾行礼 · 2026-12-26 上海

交 P45 的 V14-Town 美术预制。青棠仍是 `guard`。06B 常服按鞘巡视，06A 节装抬铃盾、提直剑，红缨随头部转向后落。造型按两张已选原稿，包括各自的朝向；新动作由本包定稿。P45 已获图集路径和摘要，P51 已获独立键的兼容数据。正式接入依赖 V13，V14-Join / V14 另验。

[两套同相 4×](review/costumes.png) · [南门切换与还原](review/switch.png) · [关键格和接点](review/poses.png) · [原大透明循环](review/06A.gif) · [运行图集](atlas/06A.png) · [时序及握点](timing/06A.json)

## 接入 P45

- 取 [06A.png](atlas/06A.png) 到 `Assets/Resources/P4/idle/06A.png`，SHA-256 `fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb`。沿用 06B 的 Point、Clamp、无压缩、无 mipmap、NPOT 不缩放设置，允许宽度 ≥1536。常服沿用 J26 的 `P4/idle/06B`，与 J39 图集一致，不重复打包。
- `Assets/Campaign/Runtime/Features/residents/ResidentStreet.cs`：`Art(index, false)` 在缓存命中前按 `guard` 当前造型选择图集。换装、取消、写失败、换角或 Mod 状态变化时重新判断缓存。P51 仅按对应造型独立匹配，Mod 不完整则整组回相应内置图。内置 06A 缺失或尺寸不符，取内置 06B；两者均不可用走 `P4/portraits/guard` 四格。头像始终沿原入口。逻辑、选择保存、预览和恢复由 P45 接线。
- `Draw` 用原时钟，`(floor(unscaledTime / 0.120)+15)%24`。横条 1536×64，格 64×64，共 2880 ms。世界 (756,676)，左上系 `footEdge=(32,58)` 为两靴下缘基准；保持原姓名、脚印、投影和点击区域。全套换图，两个造型之间不插值、不翻转、不复位时钟。`grip` 是剑手，`support` 是盾后握持的投影标记，`tip` 在剑尖内，`guard` 为护手，另有腕甲、盾肩、铃纹和缨羽的坐标。握点是像素索引，显示时取整。离线索引不要求运行时解析。

## 复验

项目根运行 `python -B .agents/plans/p4/prep/P62/source/check.py`。已核对 [14 个输入与 37 个输出](sha256.json)，输入路径相对 `.agents/`，输出相对本包；不含本记录和清单本身。J26 清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。脚本在 `.agents/tmp/p4-prep-p62/` 取经校验的副本。无需 Unity。

实测：Blender 5.2.6 LTS 重开 [动作源](models/06A.blend)，9 件模型、正交相机、骨骼与 25 个姿势（含闭环）一致。06A 24 格含 19 个不同画面，双靴不动；第 0、23 格与闭环键等于原稿。剑尖纵向跨度 4.357 px，24 格均与盔、脸留空；剑手所在层与上身最少重叠 21 px，握点周围 7×7 每格均有实交，盾肩所在层与上身最少重叠 107 px，名牌最小净空 3 个原生像素。首轮发现举剑时靠近盔檐，剑腕外移一像素后重验通过。

实查 [10 层 ORA](layers/06A.ora) 合成、[逐格 PNG](frames/06A/00.png)、GIF、双套 48 格与南门 48 拍同相切换回放；两次换装均保留原时钟，像素与 J26 底图及角色叠合一致。反例：错误居民、错造型、脚点偏移、缺格、半透明、鞋底损坏、握点落空、帧时长错误，8/8 被离线校验拒绝。镇景及名牌是预览合成，未作实机签收。

重制按 [制作说明](DECISIONS.md)、[动作轨](source/motion.py)，在根依次执行下列命令。默认复用本机 J39 便携 Blender，可用 `P62_BLENDER` 指定可执行文件，`P62_FONT` 指定中文字体。重制会写本包；`.blend` 含会话数据，比对画面后才可重封清单。

```powershell
python -B .agents/plans/p4/prep/P62/source/build.py
python -B .agents/plans/p4/prep/P62/source/review.py
python -B .agents/plans/p4/prep/P62/source/check.py --seal
```

回退：接入方撤 06A 选图差分、清角色图缓存并移除新增资源；继续使用原 06B。此包没有新存档字段。正式导入、同版角色切换、真实交互与真人验收仍待后续。仅写 P62 与其独占临时区，未提交。`D:/dnf` master@0ae590c。token 用量或压缩阈值不可读取，无法精确判断 90%；共享交接由龙统一维护。
