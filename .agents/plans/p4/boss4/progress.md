# C4-04 晷心深庭 · 守晷人

2026-12-26 上海，D:/dnf，策划 4.0 自定稿。相对 `.agents/tmp/m4-sound-win64/Project/Assets`，替换 `Scripts/Combat/CourtEncounter.cs`、`Scripts/Adventure/CourtCues.cs` 为本包 [规则](Replace/Combat/CourtEncounter.cs) 和 [场地提示](Replace/Adventure/CourtCues.cs)，[KeeperHud.cs](Runtime/KeeperHud.cs) 与 M4Game 同程序集，普通 `FightHud()` 末调用 `ShowBoss4(game.Battle);`。1280×720 的 (198,150,884,48) 显示可改键的行动提示和同源倒计时。沿用 beast4 六套守晷人表和三种起手，新增 `court_echo` 为地面事件，非新施法姿态。存档、配置和常规首通掉落不变。

- 一相：远处快追，近身举针，1050ms 锁住正面分昼弧。命中时贴背（横向 ≤96、纵深 ≤38）或正面完美格挡，收招露核 1570ms。漏刻汲能锁脚 1350ms，离圈免伤；破势打断则开核 1550ms。封时镜留下可切开的双列墙，缺口轮换。三招后常规露核 1920ms；开核后从外壳的 45% 伤害恢复为全额，允许破势命中。
- 半血倒序：封时镜起手时记住金圈，另一侧出现青色表盘。亮口对准青盘，沿纵深穿口或直接斩墙均可。落墙后 1200ms 回刻只打一次，脚底仍在原点半径 80×39 内受 86 基础伤害，可正挡。站进青盘（43×24）到回刻时刻，整墙消失，守晷人被拉回记录点附近，破防 2650ms；来不及至少离开原圈。之后汲能、弧斩，第二相绕背/弹反的三招后开核延至 2770ms。击杀、换相和重试均清除未结算的记录。
- 思路：结合项目已有 [手操回看](../../m4/video-review-6/comparison.md) 及 2021《像素勇士传说》手动讨伐（`dnf.17173.com/content/11242021/090145873.shtml`），和 DFO 官方雾神的时间节点响应（`www.dfoneople.com/news/updates/4165/System`）、纳波尔的区分预警与可反制招式（`www.dfoneople.com/news/updates/4537/Content`）。取手动调位、限时反制及成功回报；逆时换位和晷盘均为本项目原创。

根目录 `pwsh -NoProfile -File .agents/plans/p4/boss4/Checks/Run.ps1` 已通过。Unity 2022.3.62f3 Roslyn 编译冻结版 + 三件运行脚本 + 调用点，只有 B 既有三个未用字段警告。120Hz 真实规则：84 级基础数值，两路线开局延迟 0–200ms，M4 BattlePilot 输入 50/50 场通关、进入二相 50 次、触发回刻 100 次、最低剩 204 HP，逐 tick 事件及状态双重回放相符。8 个边界点实走到盘、贴背/精挡/破势、普通闪避、静止败退、圈边界、暂停、重试及切房清理均通过；显示验证使用离线像素探针，未启动编辑器或 Player，人手走位和画面遮挡待整包实机验证。

token 用量或压缩阈值不可读取，无法精确判断 90%。本文件仅在独占区交接。
