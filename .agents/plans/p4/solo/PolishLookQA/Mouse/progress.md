# 伤害数字外观 · 鼠标验收

仅在离屏 Win64 D3D11 子窗口按 PID 校对后发送点击并读取游戏窗口。基于 `PolishLookQA` 的 `mouse` 模式，隔离玩家身份和存档。测试档是前版四关首胜 `polish-qa/rewards-gbvpu280/profile-extend`（120 金），摘要 `3bb66f080a75fbaacbd2a48d8a86dbd960b85a5c7a9cd5567fcc2d781c030157`。无角色或金币注入。

交互：街道 → 冒险册 → 角色 → 商店 → 随机道具 → 选择、启用霜棱 → 预览未解锁的街机、尝试点击不可用按钮 → 核对购买 → 取消 → 再次核对 → 购买 → 主动启用所得外观 → 角色 → 直达伤害数字 → 返回街道。检查每次状态、角色存档摘要及结尾档案差异。

预演 `preview-all-s7qvvky0`，`run-polish01` 与 `preview-rzhzoypb` 源码组合；证据 `.agents/tmp/polish-lookqa/mouse/click-__efijiy/`，`evidence.sha256` 摘要 `cb3882b1fd1380cd796c1f230c993e156a53b3caeb46b25703c7bb7c3de36463`。操作、状态、档案差异通过，抽到街机，100 金，重开角色入口仍为街机。预览和取消没有写档。六套样式、核对和角色页在 1280×720 可读。落盘操作后个别窗口读回仍处于上一帧，故正式版延长这三处等待。

正式版执行：`python -B -X utf8 .agents/plans/p4/solo/PolishLookQA/Mouse/pointer.py <trial 目录> <raw 清单摘要>`。仅读取隔离测试副本，执行完重新校验包和该副本。
