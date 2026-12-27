# 暮铃镇的六位居民 · 2026-12-26

已交付 [镇内试摆](street.png) · [待机动画 APNG](idle.png) · [逐帧与头像](preview.png)。策划 4.0 本轮授权组内自主定稿，未标记为用户亲验。

`Resources/P4/portraits/` 仅含 12 个 Unity PNG。与 `../residents/Runtime/ResidentStories.cs` 中严砧、栖笛、桂婆婆、璃灯、庄伯、青棠顺序一致：`smith, bard, granny, mage, mayor, guard`。每个 ID 一张 256×64 图集，从左向右 4 帧，4 fps，1 秒循环，单格 64×64 自左上脚底 (32,58)；另有 `_face` 后缀 96×96 透明头像。`ResidentStreet.Art` 用 `P4/portraits/<id>` 或 `P4/portraits/<id>_face` 加载，Point、Clamp、关闭压缩/mipmap 与 NPOT 缩放，投影由居民组绘制。

`characters.py` 调用项目自有 `npc-v01/source` 的 01A、02A、03A 画层，仅在内存使用；另三位按同一色阶新绘。`build.py` 分层驱动呼吸、配饰摆动和高光，鞋底固定。主项目根运行 `python -B .agents/plans/p4/portraits/build.py`（Pillow），再用 `python -B .agents/plans/p4/portraits/street.py` 按居民代码坐标重新合成。所有资源均为本项目原创。

实测六人各四帧互异，四→一循环复位，底部两行鞋底不漂，站街帧边缘留白，12 张 RGBA 回读无损、Alpha 仅 0 与 255。核对居民代码路径、UV、锚点，目视检查逐帧表和 v02 地图六处离线合成。参考 pixelcore 的角色与循环规范；其 WebGL round 未运行成功（本机无可用 Chrome，Edge 启动即退出），未把它计为通过。未启动 Unity，运行时显示由主会话联测。

token 用量或压缩阈值不可读取，无法精确判断 90%。
