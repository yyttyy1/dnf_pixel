Handed over early at min 21 of 45 (47 %), NOT DONE. Open: none. Reason: 优先先交可调用素材再完善；37 姿势、370 组合和左右镜像均已读回，供 J46 和 J49 立即接线。.

# J47 · 剑士可换袖与换剑的 Sprite 分件

**可交付：** [四剑、空手与横斩姿势](compare.png) · [袖型与握柄近看](sleeves.png) · [索引](index.json) · [离线索引](index.js) · [读回验算](verification.json)。上方是 PixelCore 计时工具的原始回执：提前交给接线方，纸样检查无未结项。工程接入、真人验收不属本包。

**素材。** [parts](parts/) 为 371 个 256×192 透明 PNG，含共用的全透 `none`。1 个待机、36 个横斩姿势，各 1 个共用身体、1 个前景手指、两套袖型各 2 片、4 张整剑。不读取成套成图；例如切换剑只需更换 `frame.weapons[id].image`。`base` 原装短衫、`sleeve` 镶金宽袖归上身；`worn_sword` 旧制短剑、`watchman_blade` 巡林人短刃、`tempered_blade` 暮铁长剑、`gatebreaker_edge` 断门锋及 `none` 空手归武器。头、表情、下身在样例的共用身体内，本包展示衣袖与武器两项互换。

**使用。** `index.js` 在 `file://` 直接提供 `window.J47`，全部文件名相对本目录。面右，左上原点，32 PPU，像素中心索引水平镜像 `x′=255−x`，连续空间枢轴 `(128,192)`，足底基准 `(128,179.5)`；所有层同框原位画，整体翻转，保持源帧 `feet`。`gripMain`、`gripOff` 是姿势固定的双握；`guard`、`tip`、`pommel` 是外观落点，不能用来改判定。

```js
function layerPaths(frame, sleeveId, weaponId) {
  const s = frame.sleeves[sleeveId];
  const w = frame.weapons[weaponId].image;
  return frame.weaponBehind
    ? [w, frame.body, s.back, s.front, frame.hands]
    : [frame.body, s.back, w, s.front, frame.hands];
}
```

**时轴与遮挡。** `frames[0]` 是原稿 `i00` 单一待机姿势；其余按 `ms` 升序取 `x000…x520`。空挥时长 520 ms，`x249` 本有 11 ms，仅命中时加 `hitstopMs=70` 到 81 ms；`x520` 为退出姿势，不额外计时。0–205 ms 为剑在背后，205 ms 时刃面可能完全被遮住。340–373 ms 护手在前，双手画在身体层，手指前景为全透；362 ms 五点同坐标，采用正面护手，勿按零向量旋转。392 ms 起副手重新压柄。

**来源。** 待机读取 `.agents/art/swordsman/2026-12-25/outfit-motion-v01` 原第 38 格，衣摆、膝、靴的补底与待机整剑来自 `.agents/art/production-v1/I1/rework-v02/blades/parts`。横斩使用 `B1-recovery/H7` 的无剑 `Body` 与时序、`H7/clean-b/source` 独立双手、`H11/parts/H7` 的宽袖，保留拇指轮廓。横斩用 [blades.py](blades.py) 按四款握柄、护手、尾穗、平刃形状重绘，共用原始动作轴；与 J46 的外观 ID 一致。原画、候选、Unity 文件均未写。

**从项目根复跑。** Python 3.13 + Pillow 13，纸样使用 Windows 微软雅黑。`build.py` 只写本目录分件及索引，`verify.py` 从磁盘读回，`compare.py` 只输出展示图。

```powershell
python -B .agents/plans/p4/next/J47/build.py
python -B .agents/plans/p4/next/J47/verify.py
python -B .agents/plans/p4/next/J47/compare.py
```

**验证。** 正向 370 组合和反向 370 组合一一比较，37 份原装空手逐像素还原，4 款待机武器的整件、遮挡蒙版和手持结果均与 I1 一致。主副握检查 292 次、剑轴落点 736 次；换袖不影响前景手指、脚与前景武器，换剑差异限定于所选武器像素。读回摘要和分帧差异见 `verification.json`；PixelCore 过程稿留在 `.agents/tmp/p4-j47/`。token 用量或压缩阈值不可读取，无法精确判断 90%。
