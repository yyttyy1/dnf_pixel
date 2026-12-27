# P66 · 锦鲤绘铺 · 2026-12-26 上海

M-TOWN 独占预制完成。直接打开 [离线工具](index.html)，配套 [使用说明](README.md)、[原创示例 ZIP](jade-koi.zip)、[展开清单](Mods/Towns/jade-koi/town.json)、[全镇实图](preview.png)、[纸鸢保护层](protected.png)。仅在 P66 与 `.agents/tmp/p4-prep-p66/` 写入；不涉及正式档、根工程或共享记录。

**依据与产物。** [30 份输入指纹](inputs.sha256)，J26 `candidate.sha256` 为 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。校验 `TownV02/town_base.bytes` 和 [P52 定位表](../P52/slots.json) 的 `basis=43f87b3bf2aa0fac42c989a080f3bade201b83428aa62fe739c08b6f1c9a477b`。P63 [索引](../P63/index.json) 核对两幅真实灯会图。复用 P35 的本地 ZIP STORE、原色单次映射、对照与还原交互、浏览器回放骨架。原创鱼纹、釉浪、木牌、铺石、风幡见 [art.py](art.py)、[透明图集](author/jade-koi.png)、[图集索引](author/index.json)。按 P52 固定像素和二值透明度出图，放大与镇图实景对照过，亮色集中在鱼身，铺地为浅刻纹。

`build.py` 读取经核对的上游，生成自足的 `sheets.js` 和作者图集。交付时 `index.html`、`studio.css`、`studio.js`、`sheets.js` 保持同目录，包内无需服务器或运行时依赖。预览 17 个图层输入，J26 十二处交互点及南街阵标注。叠放为底图 → 四个装饰 → 桥钟/救援等状态 → 各章 A 支装饰示例、传闻、P63 原花灯、南街标识。无花灯则隐藏 `festival`。静态对照不模拟真人走位、五门内场景、人物与动态提示。

**复验。** 在 `D:/dnf` 执行，需 Pillow、Node 22+、Edge（可用 `CHROME` 指定 Chromium）及项目 Mono 编译器。默认入口不重绘原创包；仅需重绘时运行 `art.py`，会重写 `Mods/Towns/jade-koi` 的四图及清单。`replay.py` 从现有原稿重建页面数据、图集和截图，浏览器下载及编译只在 P66 临时区内。

```powershell
python -B -X utf8 .agents/plans/p4/prep/P66/replay.py
```

实跑 Edge `file://`：四章 × 未修/修桥/修钟 × 隐藏前后 × 平日/铜叶/纸鸢，72 组全图逐像素对照。平日恰三槽改变、节日恰四槽改变，所有框外像素一致；关闭、再挂可恢复。16 个非法输入均拒绝，含全透明、破损、过大、错误尺寸、非法名称和空选择；导入失败保留之前的图。改色、还原、单图导入、390 px 宽度通过，无页面异常。

ZIP 校验 CRC、清单、路径、文件数及像素。示例 `jade-koi` 的清单和四图与源文件逐字节相同（ZIP SHA-256 `8be553e59c4c8df812f9f44cc725cc7bb060fd811496acf64e3ae42121d22bf0`）。自定义 `river-silk` 删招牌、改屋顶主色且保留 alpha；`silk` 只导入图至铺地槽。复用 `P52/replay.py:compile_loader` 与 `PackCheck.cs`，编译真实 `TownModStore.cs`（`5265bad07159fdda0bc9e18f4475a3b77840bf1f0a61c7154068ae7c226f4349`），三包均读入。六项反例：错基线、额外剧情字段、非法槽、坐标、重复槽、错文件名，只拒出错整包，另两包可读，恢复原件后三包复过。

**接入和回退。** 正式 v1.4 M-TOWN 依赖 M-NPC 与 V14，按同版镇图、P52、P63 和 P45 状态再验。换基线须重新核对坐标和保护层；不能只换摘要。关闭入口或移走示例目录可回退；游戏停用时使用当前剧情原景。未启动 Unity/Player，未做同版签收、真人或实体双机，未提交发布。token 用量或压缩阈值不可读取，无法精确判断 90%。
