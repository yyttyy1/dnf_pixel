# 樱花春庭 · 2026-12-27 上海

交付 [游戏底图](town_base.png)、[原尺寸四个镜头](preview.png)、[状态对照](states.png)、[绘制源](spring.py) 与 [复核摘要](verification.json)。底图 RGB 1536×864，SHA256 `b74ef524b1ba84d6af197a7471b96b05130a1e5f13284218332719aa4c2dcf5f`。TownSwitch 与 sword_build 已收到。游戏仅装底图，运行时恢复默认选「还原原貌」；代码安装及逆向卸载由 [TownSwitch](../TownSwitch/install.py) 统一处理。

复用项目 `production-a/layers-v02/tiled/DuskTown.tmx` 及外部 TSX 的位置、原建筑和路材。自绘枝冠、暖白与青瓷筒瓦飞檐、林边、溪影、落花和五瓣石刻；新增立体图层避让断桥和修桥两份行走掩码。底图不含剧情、NPC、HUD。底图及夜市均在相同项目目录按以下命令复核，Python 3.13 / Pillow 13.0.0。去掉 `--check` 可重建。

```powershell
python -B .agents/plans/p4/ui/TownSpring/spring.py --check
python -B .agents/plans/p4/ui/TownLantern/lantern.py --check
python -B .agents/plans/p4/ui/TownSpring/verify.py --check
```

实际两次生成字节一致。Tiled 静态 00–14 原层重组对 J34 原图像素一致。七张透明状态与 Tiled 导出吻合，按 TownCanvas 顺序合成初始、桥路、钟路三张 RGB 结果各不相同，逐项状态亮度变化均非零。15 个章节图块单独在 TownDecorations 的原位合成都有可见差异。四镜头按左上起为南门、圆庭、桥路、钟路；四倍对照左初始右切换，依次是桥、钟、旅馆、裂墙、门灯、街灯。均为离线原生素材复看，不代替 Unity、玩家输入和实机截图。

Pixelcore 按本项目的 Tiled 静态底图流程使用分层、光照和 `look.mjs`，没有 WebGL 页面与 round 签收。春庭参考对比 15/16，通用 256 色限制未通过（本图 3221 色、原底图 72563 色），保留原有混色和状态边缘。未修改 J34、游戏档和其他组文件。当前分支 master，token 用量或压缩阈值不可读取，无法精确判断 90%。
