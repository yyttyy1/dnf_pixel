# F3 · 五招预警 v01 · 2026-12-25

13:23 上海｜核对 H7、CombatSliceView、EnemyBrain、CombatActor、BattleSimulation、AdventureSession 与两张敌表。冲锋实判宽×深 308×76 / 356×82 / 386×86（可截短），石头 106×80 为矩形，砸击 174×94 为椭圆。初稿采用深紫描边、暖铜箭头、矩形内收靶、重砸齿边，裂盾/整盾区分破势。已与 E2 确认 450 ms 出手；S2 铃中心 (597,202)。尚未接入。仅写本包。

13:32 上海｜首版 `atlas/` 12 张 RGBA 图集可读，[范围与灰度](review/range.png)及 `manifest.json` 已出，S1/S2 可以只读取用。静态核查：`EnemyBrain` 的 `onWarning` 未调用，`AttackSequence` 仅初始为 0，无递增；按目前代码自然打不出 `gate_slam`，该招仅做离线展示，已报主会话。接下来交 E1–E3 叠图、回放与 QA。

13:42 上海｜v01 完成，待审。对 E1–E3、S1 三张预览及 S2 双态复核，已增强整盾、飞石尾迹和钟波，撞墙火花移到盾面高度，修正落点角饰左上 2 px 越界。最终 13 张图集、143 格；60 帧实判区域差异 0，576 次贴墙范围检查通过，APNG 原速及三倍慢放时长已复核。入口：[原寸预览](review/contacts.png)、[原速](review/native.apng)、[慢放](review/slow.apng)、[可读性](review/shapes.png)、[说明与事件接入](README.md)、[源](warnings.mjs)、[帧表](manifest.json)、[复核数据](audit.json)。只在本包内写入；未改规则、角色、Git 或 Unity。首领选招及警告事件缺口仍待主会话处理。token 用量或压缩阈值不可读取，无法精确判断 90%；交接由主会话统一保存。
