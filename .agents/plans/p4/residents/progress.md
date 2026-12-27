# 暮铃镇 · 街坊回访

2026-12-26 上海，`D:/dnf`。按策划 4.0 自决稿，交付 `Runtime/ResidentStories.cs` 和 `Runtime/ResidentStreet.cs`。六人各有山道、矿井、裂谷、深庭、试炼、归乡六组问候；闲谈与追问随已提交委托、修复选择、开放路线和结局变化。严砧看第七班，栖笛看迟归渡口，桂婆婆等点灯人，璃灯查无名星位，庄伯分桥、钟、普通山道，青棠在南门等交班。对话不下发任务或奖励，不更改存档。

1. 复制 `Runtime/` 至主程序集，同时使用 `../wardrobe/Replace/Adventure/TownCanvas.cs`，该文件已在主角绘制前后分别调用 `ResidentStreet.Draw(world,false/true)`。依赖 `../portraits/Resources/P4/portraits/` 下 `smith,bard,granny,mage,mayor,guard` 的 256×64 四帧图和同名 `_face` 的 96×96 头像；脚心 (32,58)，每秒 4 格。
2. `M4Game` 自由走动时，在 `TownHud()` 的 `if (tab == 0 && !game.SiteMenu)` 末尾、`return` 前用 `if (ResidentClick())` 调主会话的居民页开启方法；点击可见人物或名签将预选对应住民。`DrawResidents(Rect area)` 供 900×450 组内绘制；父级控制开关页与冻结输入。无其他生命周期回调。
3. `pwsh -NoProfile -File .agents/plans/p4/residents/check.ps1` 通过，Unity 2022.3.62f3 Roslyn 编译 B + 换装版画布 + 两份运行脚本，共 77 份，只有 B 原有的 3 条未用字段警告。两张掩模均从南门可达六人脚点，传闻与开放/回访分离、修路三分支、交付后换章及结局验证通过。未启动 Unity/Player，最终开页接线、贴图齐备及鼠标体验由合包验证。

写入仅本包与 `.agents/tmp/p4-residents/`，未提交。token 用量或压缩阈值不可读取，无法精确判断 90%。
