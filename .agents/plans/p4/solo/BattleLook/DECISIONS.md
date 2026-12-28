# 战斗 UI · 剑士预览 / 原创三案

Deliverable ui · Unity IMGUI 实装，使用现有游戏与像素资源。
Anchor .agents/tmp/p4-fightfilm/take-cj0x5h70/check.png

FRAME 1280×720；站街 94px 战斗目标约 94px，旧版 139px。全图不裁边。HUD 1280×720 虚拟坐标，2px 为主要线宽，绘制整数像素。
INPUT 自有 4 章世界、角色、音效、键位；参考动作 RPG 的观察顺序、快捷操作及像素分色，不复用外部图标、角色或布局。
PLANES 战斗中央 y=218..579 为净空，怪物读条、伤害数字和世界预警独立，技能与资源在边缘。上部 y=6..114 可用，避开右上 x=1050..1279 整块（总控有切换按钮、地点和暂停）；下部 y=592..717 可用。x=14..1266。y=117..217 为统一的提示、连击和首领处理。
SHAPES / MATERIALS A「熔金双仪」底部红蓝玻璃双仪、黑铁黄铜嵌框与技能槽，B「苔灯旅团」左上叶片木牌、分格红心与蓝露、底角轻巧木质书签技能栏，C「霓虹断层」低墨色街机切角、错层高亮长条、底部不对称指令带。三者布局必须不同，少整屏底板和空槽文字。
LIGHT / PALETTE 各自 8–20 色，2–4 级斜上高光、硬阴影、边角像素簇；干净的大形优先，亮点不超过整体 2%。
MOTION 真实战斗变化驱动，血蓝、技能冷却、可用性，禁止虚构数据。FORMAT 16:9，玩家改键，长键名，空槽、装配、连续指令、满血/残血、无目标、多敌、危险提示实拍检查。

## 接口

每版交单一 UTF8 C# 文件，namespace DnfPixel.Adventure 的 public sealed partial class M4Game 中各自 `void DrawForge(FightRead f)`、`void DrawGrove(FightRead f)`、`void DrawNeon(FightRead f)`，可用 `font` 和 UnityEngine.GUI，自己的字段和方法加前缀避免冲突。保证无资源依赖，勿操作输入，GUI 状态要恢复，不改变逻辑。

龙提供 `FightRead` 数据类，成员：`string Name` (玩家名), `int Level`, `float Hp, MaxHp, Mp, MaxMp`, `string Foe` (目标名，空串无敌人), `float Life, MaxLife` (目标血量), `bool Boss`, `int More` (另有几个敌人), `FightSlot[] Slots` (7到10个，顺序普攻、追斩、破势、回风守、跳跃、借风印、折霞三渡，后面最多三个已装配技能，未装配不入列)。`FightSlot`：`int Icon` (0..9), `string Key` (可改键，有长键名), `string Name`, `string Note` (冷却如1.2、连招就绪等，常态为空，最多4个汉字)，`float Ready` (0..1 填充进度，1=已就绪)，`bool Active, Disabled`。允许鼠标悬停由龙统一绘制技能说明。

共用绘制方法（龙提供，不要定义）：`void FRect(int x,int y,int w,int h,Color c)`、`void FText(int x,int y,int w,int h,string text,int size,Color color,TextAnchor align=TextAnchor.MiddleCenter,bool bold=false)` 自缩长字；`void FIcon(int id,int x,int y,int size,bool dim=false)` 正方形，建议 32 或 48px，已自带多色像素但无边框；`void FHover(int index,int x,int y,int w,int h)` 注册 Slots[index] 的悬停范围，必须在每个槽调用。私有局部颜色用 new Color32。敌人机制、连击、特殊提示、暂停、场景名、切换、悬停气泡均由龙绘制，三个样式不用绘制这些部分。
