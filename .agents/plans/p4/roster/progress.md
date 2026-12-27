# 04 · 剑士名册

2026-12-26 上海。六个活动席位，创角、预览确认、选角、改名、二次确认归档与同 ID 恢复。鼠标或 Tab / Enter 操作。名字允许 1–12 个 BMP 汉字、字母、数字和 `_·-`，至少一个字母或数字，去首尾空白，按 NFKC 与大小写无关方式查重，归档角色也保留名字。剑士头像取本项目冻结 B 包 `TownV02/Hero/base.bytes` 的 i00（1620,832,88,128）；装束由 wardrobe 页管理。

接入：复制 `Runtime/` 与 `Resources/` 对应内容；`M4Game.Awake` 中在 config 初始化后用 `new Campaign(config, RosterSavePath())`，主界面在 900×450 局部区域调用 `DrawRoster(Rect area)`。主工程提供 `void ReloadRoster()` 重载当前战役场景；同 partial 可用 `RosterName` 和 `RosterId`。角色名输入框 `P4RosterName`。界面使用 `UnityKeyboardAdapter` 转键，不推进战斗时钟。

`DataFolder/save.json` 仍为原始剑士，其他角色在 `Characters/<32位小写GUID>/save.json`。`characters.json` 单独保存名册和上次选角；内含版本、校验和，写入时加锁和校验观察值，完整写入后回读再替换。新建经 Campaign 写出独立首档后才发布名册；极端断电可能留下未登记的新目录，不会复用编号。归档只改名册标记，不移动或删除原档。名册异常回退 `.bak`，两份都不可用则保留原件并锁定名册编辑；不能用改名改变档案路径。按键和显示、声音偏好沿用现有共享设置。

复跑：项目根 `python -B .agents/plans/p4/roster/verify.py`。本机 Unity 2022.3.62f3 的 Mono 与 csc 编译冻结 B 全部脚本和本包 HUD，通过 29 项检查：真实 Campaign 创建、独立金币、旧档字节保留、跨重启选择、改名、归档恢复、六席上限、中文规范化、失败回滚、失效窗口拒写和损坏名册恢复。用例在 `.agents/tmp/p4-roster/` 私有目录写档，场景重载以空实现代替；Unity 实际输入法、焦点与场景切换仍须合流后验证。未运行 Unity 或 Player，未触碰玩家档。token 用量或压缩阈值不可读取，无法精确判断 90%。
