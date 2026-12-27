round: HAND OVER REFUSED at 56 % (min 25 of 45): 11 min of the user's budget are unspent and 6 things are open:

# J55 · 试衣镜肤色包

2026-12-26 上海，D:/dnf，master@0ae590c，未提交。**数据已冻结，J50 可接入。** 原色、瓷白、蜜桃、浅麦、古铜、深栗按角色分开映射。首行是 PixelCore 美术签出状态，详见待验项。

## 接入与交付清单

- 浏览器离线加载 [palette.js](palette.js)，已内含 `apply.js`。以 `window.J55.tones` 顺序展示 `original / porcelain / peach / honey / bronze / chestnut`；原色展示取 `tones[0].swatches[role]`。数据导入使用 [palette.json](palette.json)，J56 图集走这条路径。两者选一。
- `window.J55.apply(imageData, role, toneId, path)` 在原图层 **256×192、左上起始、RGBA** 上原地写入并返回同一对象。`role` 为 `swordsman` 或 `summoner`。`path` 用含包名的原图路径，如 `J58/parts/front-i00/body.png`；短路径须唯一或蒙版一致。每次从未着色的图层副本开始，换色后才合成、镜像和缩放。传 `original` 不会把已着色副本复原。J58 左向已镜像，背面沿用 `weaponBehind`。
- `masks[role][path]` 为一维像素序号和长度交替的数组，起点 `y*256+x`。仅在蒙版内、Alpha 255 且源 RGB 命中 `maps[role][toneId]` 时改 RGB；原色、未知角色或色号、无蒙版、尺寸不符均原样返回。武器不参与。新图层或路径变更须重新核对遮罩。
- [review.png](review.png) 为原格 10 姿势 × 6 色，未叠武器；`.agents/tmp/p4-j55/deep.png` 为深栗列最近邻 4×。[DECISIONS.md](DECISIONS.md) 记录造型约束。制作源 `build.py / apply.js / review.py`，校验 `verify.py / check.mjs`，离线辅助 `offline.py`。本次仅交接，未重生资产。

## 核验依据

- [checks.json](checks.json) 原有记录：剑士 J47/J53/J58 各 37/6/24 帧，召唤师 J48/J54 各 216/240 帧。860 个图层 × 6 色共 5,160 次，变更像素累计 772,715，排除 813 个武器路径。收尾逐文件复核 `palette.js`、`palette.json`、`review.png` 的 SHA-256，3/3 与记录一致。
- 既有 Edge 离线截图 `.agents/tmp/p4-j55/tmp9tcq7ku3/result.png` 显示 `PASS 30`，对应 `offline.py` 在 `file://` 页面用 Canvas 验证的 5 个样本图层 × 6 色。收尾仅回读截图。
- [J58 最终版](../J58/progress.md) 四向各 6 帧，144 个分层蒙版、19,357 个应换肤像素与 J55 完全匹配。对应 `J58/index.json` SHA-256 为 `42ca3c12d901af4bf3d82fc39a90bc310dbccc636371fe1bdec523662a2b7b2a`。原斜侧仍用 J53。
- J56 证据根 `.agents/tmp/p4-j56/verify-2c1nlp9c/`。`release/checks.log`、`development/checks.log` 均记录六色回放通过。收尾按 [check.py](../J56/check.py) 的读图顺序把 1,669 层原 RGBA 输入 [pixels.cjs](../J56/pixels.cjs)，与 `development/layers.json` 保存的图集摘要重比，**5,949/5,949 通过**，其中 J58 为 961 次。包含武器原色，口径不同于 J55 单包检查。未运行 Unity 或 Player。

## 待验：PixelCore 与实机

`.agents/tmp/p4-j55/shots/LOG.md` 只有 r01（21/45 分钟），`r01.1` 至 `r01.3` 是三条待填评语。`shots/rounds/r01/round.json` 列出六项未勾选：`view-drawn / side-parts / limb-split / marks-hold / whole-px / floor`。本次在 `.agents/tmp/p4-j55/` 用原计时执行 `node ../../skills/pixelcore/scripts/round.mjs --handover`，返回首行所示 `REFUSED`，未提前签出。保留原轮次与 `final.png / sheet.png` 供续验。

后续需在试衣镜原格和 4× 查看六色、眨眼与背向、换袖握剑和握杖遮挡，确认换色切回、连续动作观感及真人操作。重启美术验收时沿用原计时与原轮次，据实记录后再查签出。自动比对只证明指定图层数据一致。

token 用量或压缩阈值不可读取，无法精确判断 90%。
