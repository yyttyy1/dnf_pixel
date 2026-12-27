# P35 · 本地衣装示例与离线染坊 · 2026-12-26

已交付。直接打开 [月下染坊](index.html)；[剑士原装与试穿](preview.png)、[召唤师原装与试穿](summoner.png)、[安装和改色](README.md)。[赤枫行](Mods/Skins/ember-maple/skin.json) 15 组色值、6 张斜侧裤装和 4 张手绘背纹；[星藤裙](Mods/Skins/lilac-orbit/skin.json) 6 组裙装色；[初星模板](author/first-star/skin.json) 1 组可改。`Mods/Skins/<id>/` 可直接复制，`author/` 含独立底图和可画范围。用户侧只需浏览器打开本地文件。

**素材来源**：D:/dnf `master@0ae590c` 的隔离开发候选 `.agents/tmp/p4-j26/Project/`，清单 `e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e`。J56 两职五向首帧；剑士 J50/X 第 16、J51/battle/A 第 12，召唤师 J52/action 第 44、102，均为从 0 计数的原动作定格；夜景裁自 `P4/court/field.png`。所有服装色阶、金枫纹与斜侧拼纹为本次原创，源稿在 `designs.py`。仅预制，未改候选、根工程或正式档，未开 Unity Player，未提交。

**联接**：P33 `schema=1`、P34 按六肤同位置像素做衣料保护；`atlas.py` 与 `build.py` 读取同源脚点、原前后遮挡、武器、特效及手层。贴片 `basis` 对紧凑键序 JSON 的 `cells` 与依次排列的各页原始 SHA-256 摘要拼接后再取 SHA-256。剑士 idle 为 `355629f6d1b8184b8578627e7e72b9f7e8aeaec22be95a802b940296368d9fde`。新图集须核对底图和遮罩后重制，不能只换摘要。

**已实跑**（[输出](replay.log.txt)）：32 份 J26 输入核哈希。Python 合成 244 个分层单元，两职各五方向、两招 × 六肤，共 84 对画面有变化且 alpha 相同。Edge 以 `file://` 打开，84 组开关、还原、再穿后的画布逐一比对，改色与重置、非法编号、390px 宽度通过，无页面异常。两个原包导出逐文件一致；自定义 `jade-maple` 导出后 6 张斜侧 PNG 与主色联动且 alpha 保留，4 张枫纹不变。13 个内存负例均拒绝，含错职业、旧图集、手/武器、越界、错误尺寸、重复肤组和漏图。Python 仅供作者预检，最终接受以 P33/P34 为准。

P33 同伴回报 Unity Mono 双包枚举、独立穿戴、重载及清除通过。P34 同伴回报同版 2,988 帧 GUI/战斗纹理对照、五向六肤通过，剑士斜侧 #5 修改 355 像素，663 个肤色像素不变。此处是同伴联测记录；未做实机或真人验证。

从 `D:/dnf` 复跑（Python + Pillow、Node ≥22、Edge；其他 Chromium 可通过 `CHROME` 指定）：

```powershell
python -B .agents/plans/p4/prep/P35/check.py
python -B .agents/plans/p4/prep/P35/replay.py
```

`check.py` 后可加作者编号目录。`replay.py` 从原包重建展示页数据、底图、模板与预览，浏览器临时档和 ZIP 在 `.agents/tmp/p4-prep-p35/`。`designs.py` 是独立原稿重建入口，会重写两套示例，默认复跑不改示例包。token 用量或压缩阈值不可读取，无法精确判断 90%。
