# E1 · 巡山偶 / watcher_guard · v01

2026-12-25，上海约 13:17–13:38；原创像素动作样稿，待审。未接入游戏，未新增付费、安装或调用外部服务。项目内使用；本包图形由本轮逐像素设计，未复制第三方图像。分发表述与正式入库由主会话复核。

[冲刺与被打断](review/charge.gif) · [四倍慢放](review/charge-slow.gif) · [锁定前后](review/lock-break.png) · [E2 同尺剪影](review/lineup.png) · [全部动作](review/states.gif) · [四倍慢放](review/states-slow.gif) · [原寸帧表](review/frames.png) · [邻帧差异](review/onion.png)（前帧红，当前绿，重合灰；循环首帧比较尾帧）。

**制作与来源。** 提示：向左、低重心，铜盔前伸成钝撞角，后垂两瓣红穗，木甲留出榫头与铆钉；屈身、撤脚、前冲，破势则扬盔垂手。无预警线与击中特效。使用本机 Python 3.13、Pillow 13；参考项目 pixelcore 角色分层、运动与整像素检查方法。可编辑源 [guard.py](source/guard.py) 含铜盔、眼缝、护肩、拳套和靴子的像素色码、原生网格轮廓及明暗簇；[poses.py](source/poses.py) 逐姿指定足底、膝、手、盔倾角和停留时长。脚本拼装的研究稿，未逐张人工清稿。从工程根运行 `python -B .agents/art/production-v1/E1/source/export.py` 重建帧和检查图。`palette.csv` 是本包码表，颜色以源码为准。

只读输入：本轮 `docs/美术并行排期与提示词-v1.md` E1、`Config/{Enemy,EnemyAttack}.csv`、`Assets/Scripts/Combat/{EnemyBrain,BattleSimulation,CombatEvents}.cs`、`Assets/Scripts/Adventure/CombatSliceView.cs`。以 `.agents/art/swordsman/2026-12-25/H7/{scale.json,palette.csv}` 的 315 ms 未批准基准参照鞋底和暗色（H/I 等），另配铜、木、青眼。`../E2/frames/idle_00.png` 是同项目 E2 抛石偶原创待审图，仅用于 lineup（读取时 SHA-256 `8df9cc60b39098d864f38aeff74bbb34c48341ddd0e2053af5654885bac330bd`）。

**原图。** `frames/*.png` 无字无底，56 个时序位、47 张独立本体。128×128 原生、32 PPU、左朝、左上为坐标原点，右下边界不含；[frames.json](frames.json) 含相对时长、脚、髋、盔角、近手、接地、包围盒、RGBA 哈希。地锚 (64,116)，近/远靴 y=116/115，Unity 可取 pivot (0.5,0.09375)；若用画布底中则需扣 12 px。`shadow.png` 同锚独立透明投影。全部根偏移 0，游戏独占位移。使用时保留 `Facing > 0` 镜像，撤掉占位倾斜，勿重复缩影或闪色。

| 帧组 | 帧位 / ms | 规则与演示边界 |
| --- | ---: | --- |
| idle / move | 6 / 960；8 / 640 | Approaching 中按是否移动选循环。横移 92 px/s，单步 80 ms 对应 7.36 px；纵深 0.28 倍，尚需试走。 |
| warning | 6 / 900 | `BeginWarning` 立即锁定方向和自身 Y；触发门槛横向 350、纵深 44。看状态进入，`onWarning` 在当前 EnemyBrain 未调用。 |
| active | 10 / 500 | `watcher_charge` 520 px/s，无遮挡最多 260 px；接墙截短，不进入撞晕。`active_04/09` 为腾空。 |
| recover | 8 / 1100 | 恢复后进 Approaching，180 ms 决策延迟另计。 |
| hit | 4 / 320 | 只作普通 `FlashMs` 的受击姿势候选，不中断攻击，不增加硬直。 |
| stagger | 9 / 1100 | 破势后仍存活则清当前攻击，结束后 120 ms 决策延迟另计。 |
| death | 5 / 600 | 仅消亡演示；现有 Dead 立即隐藏本体和影子，不延迟过房。 |

双排回放按表内名义毫秒绘制，上排完整三段，下排 780 ms 演示打断，至 1880 ms 解除后对照定格。未仿真固定步进、顿帧或实际输入；全状态回放仅串样。已检查像素二值透明、无裁边、锚点与总时长，读回四个 GIF 及 56 张 PNG；目视检查姿势、剪影、叠图与关键回放取帧。待实机确认：冲刺外轮廓最远向前 49 px，横向扫掠按中心 ±24，差 25 px；纵深判定是 ±(52/2+12)=38。原视图标签在脚上 58 px 处会压脸。建议带 F3 预警在墙边与交错站位复核，保留现有判定。
