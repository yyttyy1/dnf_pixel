# P61 · 雾渡夜航 · 2026-12-26 上海

已向 P42 交付 V13-Map 预制实图与最终指纹。[原尺寸](Art/mist.png) · [登岸 2×](Preview/arrival-2x.png) · [两路试灯前后](Preview/routes.png) · [灯、帆、岔道 4×](Preview/lamps-4x.png)。对照图左西右东、上暗下亮；4× 自上而下为初态、短闪、长照。

原创像素图：手工排布轮廓、船舷、月轮、蟹蛾旗和帆手势，辅以脚本制作木纹、光影与重复草簇，按 16×8 像素拆为 3,246 块。[Tiled 源](Source/Mist.tmx) 引用同目录 `banks.tsx` 和 `banks.png`；九个绘制层，隐藏 P42 点层。候钟埠底图只用于比对材质，没有搬入原图。画面意图见 [设计说明](Source/DECISIONS.md)。

运行用 [透明图集](Art/mist-atlas.png)，SHA256 `028c8ba323670b52ee7b671f74c78def446b6be7283231293908b64d1de84be8`。P42 隔离副本将原 PNG 字节落为 `Assets/Resources/TownV02/Mist/mist-atlas.bytes`，不二次缩放。左上起、3×3 行优先，每格 640×360；[索引](Art/index.json) 记录五态、六脚点。0 水景、1 地面、2 景物始终叠合，其后 3+Route、6+试灯显示值。短闪暗相用 6，亮相用 7，长照用 8。铜色双折光与青色三穗分别指示两信号。按 P42 先画图再绘角色，手势区 x298–340、y18–32 让出 HUD。无碰撞与计时逻辑。装载失败由 P42 退镇；实施回退需还原同版整套 P42 与图集，不以初态截图替换图集。

复验（D:/dnf，Python 3.13 + Pillow 13，Tiled 1.12.2）：`python .agents/plans/p4/prep/P61/check.py`。附 `--export` 从 Tiled 重建图集及预览。已执行导出和独立复验：[输入指纹](inputs.sha256) 一致，九层和五态逐像素匹配，P42 两路各 24,121 个通行像素地面全不透明，六个脚点周边 7×5 不与状态层重叠。原图、2×、4× 已目检。临时复验仅写 `.agents/tmp/p4-prep-p61/`。未运行 Unity、Player、人工测试或正式 V13 同版签收。未提交 Git。token 用量或压缩阈值不可读取，无法精确判断 90%。
