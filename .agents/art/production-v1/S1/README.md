# S1 · 暮铃山道 v01｜待审

2026-12-25（上海 13:18–13:43，约 25 分钟），本项目原创像素背景候选。提示：古松枝铃压住左坡，夕光照进远峰和最后一道折返石阶；近处让出平整的浅土色石场，教学用单旗，双抛石用两堆练石，修桥后在右上方露出木桥和青瓦哨塔。无人物、文字、预警、碰撞或 NPC 烧入底图。

先看 [原寸山道](preview/battle_mountain.png)、[侧路 HUD 离线联图](review/06_m3_hud_1280x720.png) 和 [贴墙检查](review/07_wall_x106_1088.png)。三种布景共用一个地区与战斗平面。

| 用法 | `preview/` 无标记稿 | 独立开关 |
|---|---|---|
| `mountain_trial` / `trial_1` 巡山教学 | `battle_mountain.png` | `07a_drill` |
| 普通推进 `trial_2` 两只抛石偶 | `battle_mountain_pair.png` | `07b_sling` |
| `sentry_route` / `trial_3` 守门人 | `battle_mountain_sentry.png` | `03_sentry_bridge` 与 `07c_standards` |

`07a/b/c` 三选一。普通路径如需守门人布景，可用 `07c` 且关 `03`，避免没修桥就显示通桥。钟楼旧门 `bell_gate` 属 S2。当前 M3 只在地区级切换 `battleMountain` / `battleTower`，不会自行切换这些布景；如选用，需由主会话决定接入方式。

## 可编辑源与出处

- [OpenRaster 母稿](source/mountain.ora) 原画 597×336，默认教学，13 层。`layers/` 为对应 1194×672 RGBA 全尺寸层，底层天空不透明，其余真实透明；按 [manifest.json](manifest.json) 从后往前 Alpha 叠加。所有层位于投影和角色后，兼容单图合成。原图铺满战斗相机，32 PPU，中心锚点，Point；与 `Assets/Art/World/DuskTown/battle_mountain.png` 同尺寸，`CombatSliceView` 缩放为 (1,1)。
- `source/paint.py`、`valley.py`、`ground.py`、`props.py`：原创轮廓、离散色阶、材质笔刷与固定种子，Python / Pillow 13.0.0 本地绘制，无外部素材、付费服务或新增安装。使用 pixelcore 的静帧规划方法，详见 [DECISIONS.md](DECISIONS.md)。目视参照项目自有 `../../maps/dusk-town-rework-v1/concepts-v2/concept-a.png` 的配色与处理，不取其像素。脚本绘制的分层候选，未作正式手工清稿。
- 在本包依次运行 `python -B source/export.py`、`python -B source/review.py`。前者重建 ORA、图层、合成图与清单，**会覆盖手改母稿，手改前另存副本**。后者只读项目素材并生成 01–09 及测量值；10 为另存的局部最近邻放大检查。输入哈希见 [measurements.json](review/measurements.json)。

## 检查范围

- 核对 `Config/{WorldArea,WorldRoute,DungeonRoom,Enemy,EnemyAttack}.csv`、`BattleSimulation`、`EnemyBrain`、`CombatSliceView`、`TrainingSprites`、`M3TownGame/Hud`。坐标左上原点、y 向下。三张底图均为全不透明 RGBA，150 / 155 / 157 色。重读 ORA 各层最近邻 ×2 等于独立 PNG；按清单回合成与三张预览逐像素一致。
- `review/08_depth.png`：用 `../../swordsman/2026-12-25/H7/scale.json` 与 H1 色板、项目 IdleV2 第 0 帧。脚点 x68–1126、y424–582，后 / 中 / 前三排分别 y424、503、582。按右靴底 (64,116) 对齐，当前程序 fallback 底锚加 13 会比此处低 1 像素。脚点区灰度均值 171.97 / 255，标准差 7.02。覆盖所有 64×14 投影的矩形 `[36,1158) × [417,589)` 与独立石面差异 **0 像素**。
- `review/01`–`05`：E1 / E2 / E3 候选原尺寸，F3 图集第 8 帧（从 0 起）。巡山、守门、撞墙冲锋行程 260 / 280 / 310，纵深半宽 38 / 41 / 43；抛石锁点实判矩形 ±53、±40；砸击半轴 87、47。05 左墙截至 x68；07 守门人半径 38，中心撞墙 x106、1088，E3 返修 `stagger_00` 后盾边各余 3 像素。人物是比尺，投影及动作组合为摆样，非同一战斗时刻的录制。
- `review/09_current_vs_F3.png` 上排按当前程序中段颜色近似绘制细线及椭圆，下排按候选 F3；现有橙线在暖色地面较弱且不能表示判定宽度。`06` 用旧 `.agents/tmp/m3-captures/combat-warning.png` 的 HUD 区域拼入，缩放系数 15/14、最近邻模拟 1280×720，单格有 2 / 3 像素交替；按钮避开塔尖。没有重新运行 Unity、导入 ORA 编辑器、验证动态播放或获美术批准。pixelcore 浏览器轮检未找到 Chrome/Chromium，本次验证为静态离线合成与目视复核。
