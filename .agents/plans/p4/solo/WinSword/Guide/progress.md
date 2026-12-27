# WinSword 随包说明

全量版交付：[Full/开始游戏.txt](Full/开始游戏.txt)，UTF-8。打包时按实际存档目录替换唯一的 `@SAVE@`；与 `玩法说明.txt`、`已知限制.txt` 一起放在 `Player/` 内。旧基础版说明不入包。

2026-12-27：对照 `sword-revtwq0e/guide.txt`、同版 `TownHub.cs`、交易、拍卖、手记和默认输入配置，核对五景、冒险册入口及快捷键，补入背包操作、商会收购提示、待领邮件数量与确认取消。这里的核对为静态对照；实包结果见 [构建记录](../Build/progress.md) 与 QA 记录。

逐项静态核对 `.agents/tmp/p4-j30-fix/Project/Assets/Campaign/Runtime/`：

- `Adventure/M4Game.cs`、`Features/roster/{CharacterRoster,RosterHud}.cs`、`Adventure/TownAtlas.cs`：新档自带初行剑士，新建后自动切换；重开读出战席。`Input/InputActionCatalog.cs`、`Input/UnityKeyboardAdapter.cs`、`Adventure/SettingsHud.cs`：键鼠、改键、保存退出。未见手柄输入。
- `Adventure/{TownWalkV02,CampaignTown,Campaign,CampaignControls,CampaignHud}.cs`、`Features/j01/WhiteStoneTrail.cs`、`Features/guide/JourneyTips.cs`、`Config/Campaign/{Routes,ChapterRooms,Progression,Skills}.csv`：出生即在南门交互范围，东行白石接战，回镇原地交巡山记录。14 级旋风，南门装配。
- `Features/finale/{Homecoming,HomecomingHud,SummitPass}.cs`、`Adventure/{QuayTravel,QuayHud}.cs`：南门只标路，经南街阵至候钟埠北院，确认首胜才保存。仅核源码及配置，未启动 Unity 或 Player。token 用量或压缩阈值不可读取，无法精确判断 90%。
