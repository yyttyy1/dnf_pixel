# 首章三怪五招 · 2026-12-26

[原寸合成预览](proof.png) · [运行层](Runtime/MonsterSkillFx.cs) · [图集](Resources/P4/monsterfx/mountain.png) · [精灵切片与挂点](Resources/P4/monsterfx/cues.json)

五行依次为巡山冲撞、抛石、竖盾冲撞、砸地和二阶段撞墙。图为 `preview.py` 用 [beast1](../beast1/progress.md) 与 B 战场局部做的离线对照，省略基础预警和角色阴影；实际预警继续由 `CombatSliceView` 按判定区域绘制。

`bake.py` 从项目[原创 pixelfx 图集](../../../art/production-v1/monster-skill-fx-v01/atlas.json)、E2 石头、E1 edge-v02 / E2 / E3 锚点切片重排，保留 19 组特效、8 个石头转角，共 243 帧，2048×1024 RGBA、32 PPU、Point 无压缩、无 mip、不得缩放。`frames` 步长 7：段内毫秒、左、底、宽、高、左上原点锚 X/Y；`pins` 步长 3：预警毫秒×8、相对脚底 X/Y（右向，Y 向下）。450ms 起飞，取最后一个实际持石姿势，在前 30ms 汇入原飞行曲线，终点用锁定脚点，恢复段从技能时长识别刚清空的招式，五招恢复时长在当前同怪配置内唯一。

已对齐 `monsters` 的 `new MonsterSkillFx(root)`、`Draw(battle, stopped)`、`Clear()`、`Dispose()` 和 `OnMonsterSignal(CombatEvent)`。主入口在创建视图后挂 `game.Signal += view.OnMonsterSignal;`，仅命中和挡击需此回调；表现不读取事件队列、不改模拟。贴图归 Unity Resources，动态精灵随视图释放。

复验：仓库根运行 `python -B .agents/plans/p4/monsterfx/bake.py`、`python -B .agents/plans/p4/monsterfx/verify.py`、`python -B .agents/plans/p4/monsterfx/preview.py`。需本机 B=`.agents/tmp/m4-sound-win64/`、.NET 8 SDK 及 Python Pillow。243 帧裁切回读像素一致；对 B 的 Unity 程序集和战斗源码编译成功。以 B 战斗源码 + 不渲染的精灵记录器验证全部 20 段、略过投石 1ms 生效帧仍播碎石、双投单独打断与死亡、真实格挡/受击、敲钟、撞墙、暂停重画、重试、C2 清场。未运行 Unity 或 Player；合流后的真实遮挡和事件挂接由总协调核验。token 用量或压缩阈值不可读取，无法精确判断 90%。
