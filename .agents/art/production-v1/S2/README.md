# S2 · 钟楼旧门「旧门暮照」/ v01

2026-12-25 上海，约 22 分钟，新增开销 0。离线原创分层候选，待美术和实机验收。已选 A 是城镇方向；这张战斗稿本身未获确认。无 Unity、Assets、Config、场景、Git 变更。

先看 [可用](preview/available.png)、[已用](preview/used.png)、[1280×720 带提示](checks/05-prompt.png) 与 [撞墙](checks/04-contact.png)。前两张为 1194×672 无标记合成；后两张仅为离线对位样片。原始 16 层 [battle_tower.aseprite](battle_tower.aseprite) 可以直接修像素。`layers/` 的 16 张同尺寸 PNG 全为真实 RGBA，A 只有 0/255，画布一致，无按键、角色、文字、救援结果或瞬时波纹。`preview/base.png` 是没有铃的静态合成，切勿直接作为带铃状态使用。

## 合成与状态

1. 按 `00–13` 从下到上常规叠加。远空、山城、墙、拱门、立柱、铜机关、瓦顶、钟架、爬藤、铺地、花盘、侧墙、裂缝、近景各自可编辑。按 `BellAvailable` **二选一**叠 `14-bell-available`（明铜、长绳和红结）或 `15-bell-used`（暗铜、收绳、横闩）。Aseprite 默认亮 14、隐藏 15；两层同开会露出旧绳。差异框 `[540,144,654,310)`；钟轴 (597,140)、钟身 (597,202)、钟口参考 (597,244)。
2. 当前 `M3TownGame` 仅在选路时 `SetBackdrop`，`CombatSliceView` 只有一张背景、排序 -100。接入候选可直接切两张合成，也可底图 + 单个独立状态层。宽高 1194×672，中心 pivot、32 PPU、Point、关闭压缩与 mipmap，背景原点不动。`old_tower → battle_tower`，修钟 `bell_gate / boss_bell → trial_3`，别套用 `WorldArea.Bounds` 的城镇坐标。哨塔侧路复用首领但取 `battle_mountain`。
3. `WorldService` 互斥修复。`AdventureSession.UseBell` 只有 `BattleSimulation.RingBell` 成功后消耗一次，首领活着且处于预警或攻击时可用，无位置要求；常规不可破势的砸击也能被场景铃打断，硬直 1800 ms。失败不换状态；重试按 `BellAvailable` 重读，不能假设总是刷新。敲铃与撞墙是两个事件；撞墙硬直 1400 ms，隐藏救援由世界层单独判定。背景不露出救援结果。
4. 输出中 `checks/` 全部排除。HUD 的 `[Z]` 仅为出厂示例，运行时读实际 `InputActionId.Interact` 绑定。F3 的声波独立在打断成功后出现。需主会话接入后用两种改键、失败、成功、重试、返镇与双路线复测。

## 对位与证据

- [边界](checks/01-bounds.png)：左上为原点。剑士 X 68–1126 / Y 424–582，首领移动中心 X 106–1088 / Y 442–564，入场 (280,500)、(830,500)。首领半径 38，二阶段撞墙冲锋沿锁线在任一侧达到中心极值即触发；裂口不是局部判定。已修左下侧墙越界 4 px，复查 `[68,1126)×[424,583)` 侧墙、裂口、近景像素均 0。
- [预警比较](checks/03-warning-comparison.png)：左列依据当前可视公式近似绘制，右列青线是实际脚点判定，四张 `02-*` 为原尺寸 E3 与 F3 对位。守门冲撞位移 280，受击半深 41；撞墙冲锋 310、半深 43；左右均加半径 38，贴墙裁切。两者预警线当前只有约 6 px 粗且不裁墙。砸击规则半轴 87×47，现有提示约 75×37，地面美术不补画此差。撞晕第一帧盾沿进入侧墙画面，仍在屏内；应保留背景层级，勿将侧墙提升至角色前。
- [打断](checks/06-interrupt.png)、[960×540](checks/07-point-960.png)、[灰度与双态](checks/08-state-comparison.png)。实测旧图 1194×672；本机既有 `.agents/tmp/m3-captures/combat-warning.png` 是 1280×720 桥路实机图，仅量布局。按 FitCamera 分别约 1.07143× 和 0.80357× 近邻采样，文字为示意。两档均能看出锁扣和绳结；非整数倍率像素宽度有差异，动态抖动、Unity 实机表现和真人观感未测。

## 来源与复现

提示依据 `docs/美术并行排期与提示词-v1.md` S2：原创蓝灰砌石旧门、铜机关、裂墙和可用/已用，低反差战斗层；与 `.agents/art/maps/dusk-town-rework-v1/concepts-v2/concept-a.png` 暖色屋脊、飞檐和放射铺石呼应。`DECISIONS.md` 记录设计；背景以自写轮廓、材质色阶、固定种子变体绘制，597×336 笔触网格整倍输出，无外部图片采样或第三方素材，非模型生图或人工逐像素终稿。仅检查图使用项目 IdleV2、H7 尺度、E3 帧、F3 特效与本机系统字体（无字体文件分发）。

Python 3.13、Pillow 13、Node。根目录按顺序运行；重建会覆盖同名导出和 Aseprite，手修另存。`check.py` 需本机中文字体与 E3/F3。`manifest.json` 记录哈希、来源与范围。Aseprite 已按二进制回读比对，未用编辑器开档验证。

```powershell
python -B .agents/art/production-v1/S2/draw.py
python -B .agents/art/production-v1/S2/check.py
node .agents/skills/pixelcore/scripts/look.mjs .agents/art/production-v1/S2/preview/available.png .agents/art/production-v1/S2/preview/used.png --calm
```
