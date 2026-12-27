# P65 · M-NPC 离线作者工具 · 2026-12-26 上海

已交预制实物：[邻里新衣](index.html) · [作者手册](README.md) · [桌面](preview.png) · [390px](mobile.png) · [银杏茶完整包](Mods/Residents/ginkgo-tea/resident.json)。六位居民各一套原创色阶，桂婆婆头巾加随动作走的银杏纹。[透明图集](collection.png) 1536 × 384，共六行 × 24 帧，索引 [collection.json](collection.json)，源稿 [build.py](build.py)。支持逐帧对照、同步换色、独立草稿、原图与作品 PNG 下载、手绘横图导入、整包 ZIP 下载。

**输入**：D:/dnf，master@0ae590c，[指纹](inputs.sha256)。只读取 `.agents/tmp/p4-j26/Project` 的 `ResidentStreet`、`ResidentStories` 与六张原图，校验上级候选索引 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。复用 P35 底景、画布和 ZIP 生成函数及浏览器测试框架，按 [P51 协议](../P51/protocol.md) 核对原图文件 SHA-256。每套一位居民、一个造型、一个 `idle`，脚点 (32,58)、120 ms、原透明度，托管在 `Mods/Residents/<id>/`。输出图集 SHA-256 `b07e34546c815fefbac9c85eb9acec3b996de59934c400dc163a678c1a758f68`。

**复跑**：根目录执行 `python -B -X utf8 .agents/plans/p4/prep/P65/replay.py`。本次 Python 3.13、Pillow 13、Node 24、Edge、P51 的 Mono C# 编译探针。可用 `CHROME` 指定 Chromium。复跑重建到私有临时区，与交付文件对照。仅重制时执行 `python -B -X utf8 .agents/plans/p4/prep/P65/build.py`，会重写本包图集、索引、内嵌资源、输入记录与示例。

**实测**：`.agents/tmp/p4-prep-p65/replay-42xmvM/`。`file://` 载入，144 次原装、试穿、还原、再穿，帧首尾、换色重置和切换草稿通过，390px 无横向溢出，无页面异常。11 个非法编号或名称被拒；末帧透明度、他人图集、超限和无效文件四次导入失败后保留已导入作品。浏览器真正下载六个示例 ZIP 和 `blue-tea` 手绘改色 ZIP，核 7 份清单、路径顺序、CRC、尺寸、限额及全部 168 帧 RGBA，原图下载字节不变。P51 `verify_packs.py` 实编译 `ResidentModStore`：独立银杏茶样例 `1/0`，浏览器包 `7/0`；临时删 `f23.png`、青棠标识改 06A、璃灯借桂婆婆帧后 `4/3`；恢复后三包重新接受，回 `7/0`（接受/问题）。

**接入与回退**：按 `journey/future/links.csv`，v1.3 M-NPC 等 M-SKIN 和 V13。随 P51 同版重新锁定图集和 ID，核改图的透明度及银杏纹锚点，重制后再复跑；06A 是 V14 独立预留，不混用 06B。若不匹配，撤下相应示例，停用或移出该编号目录，回内置显示。未改游戏、真实存档、其他包或共享记录，未开 Unity/Player、提交或发布。真人、实体双机、交任务及节庆场景均待同版验收。token 用量或压缩阈值不可读取，无法精确判断 90%。
