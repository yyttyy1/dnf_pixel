# 暮铃镇志 · 2026-12-26

`D:/dnf`，策划 4.0 第 33 组。已交付 `Runtime/StoryBook.cs`、`Runtime/StoryHud.cs` 与 `Resources/P4/story/*.png`。主会话同程序集接 `M4Game.DrawStory(Rect area)`（900×450 组内坐标）、`string StoryLine`（镇内一句话）。贴图 320×88，Point，NPOT None，无压缩；[合图](preview.png)。

青棠在南门留下的红线贯穿六卷。首次阅读由序页开始；翻页、跨卷、直达卷首卷末，后续交付新事件时切换到对应页。普通山道、修桥、修钟与矿井道岔、裂谷泄口、深庭星台映射到玩家实际选项。四章战胜首领需 `clear:Cn-04` 和奖励均已写入，交付后才读下一卷；终局以 `game.Ended` 读取有效胜利。点灯人未归、点灯人已归、四个隐藏事件全解，分别显示「留门」「灯下交班」「满座」。回访后尾声随当前世界更新，属于可变故事尾页，不新增通关条件、奖励或存档字段。

`python -B .agents/plans/p4/story/illustrate.py` 使用 Pillow 合成项目自有 `layers-v02` 地图、P4 hero、portraits、monsters、mine、rift、court 和 beast1–4 稿，补红线、纸船、灯火与星位。参考 pixelcore 静帧层次、光源与配色要求，落地采用项目 Unity 自有资源合成，不是 WebGL2 引擎渲染。已目视检查 26 张合图与二次取景。`pwsh -NoProfile -File .agents/plans/p4/story/verify.ps1`：Unity 2022.3.62f3 Roslyn 编译 B 与本组共 77 文件通过，仅 B 中三个旧字段未使用警告。用 3×8×16 共 384 条构造路径检验选路、交付、未结算、终局与可达性、文字行长和资源存在性，全部通过；单角色最多 19 页。未启动 Unity、未操作玩家存档；实际字体、翻页、合并版渲染待主会话实机验证。

token 用量或压缩阈值不可读取，无法精确判断 90%。
