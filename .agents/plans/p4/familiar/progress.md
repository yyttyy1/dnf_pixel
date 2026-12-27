# 07 · 暮铃镇召唤兽 · 2026-12-26

自主定稿三只原创伙伴，共用铜铃与红绳：炉火狐 `ember` 压耳前扑，雾铃鸮 `mist` 振翅放出冰星，矿甲犰 `stone` 收颈顶盾。[循环预览](preview.gif) · [逐帧 3×](preview.png) · [可编辑源稿](paint.py)。

将 `Resources/P4/familiar/` 原样合入 `Assets/Resources/P4/familiar/`，以 `Resources.Load<Texture2D>("P4/familiar/" + id)` 读取，Point、无压缩、无 mipmap。三张均为 RGBA 512×128，横向 8 列、每帧 64×64，面右，左上起脚底 (32,56)，鸮自带浮空。上排待机循环 8 fps，下排攻击单次 16 fps，下标 3–4 发力，Unity UV `Rect(i/8f, attack ? 0 : .5f, .125f, .5f)`。玩法层掌管命中和投射物。

从仓库根运行 `python -B .agents/plans/p4/familiar/paint.py`（Pillow）完成出图并校验 48 帧透明边界、二值 Alpha、着地锚点、逐帧解码回读像素一致；已查看全帧预览，静态核过 `summon/Runtime/SummonHud.cs` 的资源名、DrawPet 尺寸与帧序，未启动 Unity，实际叠放及手感待主会话验证。本包仅写本目录。token 用量或压缩阈值不可读取，无法精确判断 90%。
