# P08 · 剑士镇内移动分层源图 → J51

2026-12-26（上海）· 源包完成，离线验算通过。索引 [index.json](index.json) / [index.js](index.js) · [逐动作对照](compare.png) · [握柄和肤色放大](details.png) · [同步换剑动图](walk.apng) · [回读报告](verification.json)。

**范围。** 独占 `.agents/plans/p4/prep/P08/`；290 个 `swordsman/town/{FrameId}` 均为移动源键，与 J53 的 6 个待机键无交集，两者并集严格等于 J46 镇内 296 键。保留原槽位：0…37、64…315。38…43 归 J53，44…63 是空槽。按完整 `frame.key` 和包路径查找。`w00…23` 每帧 50 ms、`r00…13` 每帧 30 ms，分别循环 1200 / 420 ms。衔接一律 30 ms 一帧：`s1…4` 起步；入相 00…23 对应 `pNN_1…4` 停步、`aNN_1…5` 加速；只有 00…03 和 07…10 会进入 `bNN_1…4` 刹车。`clip` 是 w、r、s、pNN、aNN、bNN，`ms` 是本段局部时间，`durationMs=holdMs`。以既有 `world.Motion.Frame` 为准，`dx` 仅保留源帧位移资料，切换装备不推进位置或重置步相。

**合成。** `window.P08` 同 J47，图层路径均相对此目录，原向右、256×192、32 PPU，连续枢轴 `(128,192)`，脚底基准 `(128,179.5)`。像素列左向 `x′=255−x`。`feet` 包含两脚跟和前掌的下边界，以 `contacts` 中的键为实际接触点，取像素 `(x,y−1)`。单手 `gripMain`，`gripOff=null`，所有帧 `weaponBehind=false`；原手掌在柄上。共 2,901 张二值透明 PNG：每帧身体、手掌、两套前后袖、四剑，空手共享 `parts/none.png`。`worn_sword` 短刃磨口、`watchman_blade` 青叶弧刃、`tempered_blade` 细蓝脊、`gatebreaker_edge` 开槽金背，`none` 清空剑及其三个外观锚。剑首、护手及主握严格使用 J46，尖端按每款长度与近地投影收短，取 `weapons[id].tip`，不用源稿旧剑尖反推判定。

```js
const f = window.P08.frames.find(f => f.key === `swordsman/town/${frameId}`);
const s = f.sleeves[sleeveId]; // base | sleeve
const layers = [f.body, s.back, f.weapons[weaponId].image, s.front, f.hands];
// 每个原格图层先在独立 ImageData 副本上换肤，再叠图，最后整体镜像、缩放。
window.P08Skin.apply(imageData, 'swordsman', toneId, 'P08/' + relativeLayerPath);
```

**换肤。** [palette.json](palette.json) / [palette.js](palette.js)（`window.P08Skin`）单独调用，六色值、原色表及算法与 J55 同源。`masks.swordsman['P08/parts/…']` 为 `[像素起点,连续个数,…]`，起点 `256*y+x`。1,740 份按路径区分的蒙版含应为空的服装层，完全排除武器。侧向使用 H7 的皮肤色阶排除表情，26 张斜侧转面按原生成器的尺寸和位置同步变换 J55 的 J53 `i00` 面部蒙版，保留眼周肤色、五官与金边。若 J51 统一加载，须在构建路径索引之前把 P08 的 `masks.swordsman` 并入原数据，或独立调用 P08Skin；J55 现有闭包不会自动拾取后加路径。

**重建。** 在本目录依次执行 `python -B build.py`、`python -B review.py`、`python -B verify.py`。需 Python + Pillow（本机 13）、Node 和展示字体微软雅黑。`source.py` 读取 `.agents/art/swordsman/2026-12-25/outfit-motion-v01/poses.py`、`motion-v06`、`motion-link-v01` 的原始绘制次序；`build.py` 跳过原剑调用、以未被遮住的整套原始笔层还原衣摆和膝靴，复用 H11 宽袖；`forge.py` 按 J47 剑饰绘制移动视角；`skin.py` 负责蒙版。上游只读。预览的 1×、4×、镇内 7/16 均使用最近邻；动图仅为 24 张行走帧内换装示例。

**已验证。** 磁盘回读 2,901 张，290 帧原装空手与源笔层去剑后相等，两袖回装原剑共 580 组与上游原图逐像素相等。检查 518 个脚触点，28 帧按原轨迹腾空；1,160 张剑均四邻域连通，4,640 次握点、护手、剑首和刃尖检查通过，最低刃像素 y=177。2,900 组换装均与独立遮挡合成相等，逐层左翻与整帧镜像相等；每帧十种组合在原格和 112×84 均可区分，换袖最少分别改变 146、26 像素。Node VM 执行两个 JS 并对照 JSON，1,740 层真实 RGBA × 6 色共 10,440 次校验，原色恒等，五套非原色仅改动指定皮肤，透明度不变。实看逐动作原格、镇内尺寸、4× 握柄和六色转面。

**待接入。** P08 没有缺失的移动键；J51 仍需合并 J53 的站姿和对应 J55 选区，实测站走交界（两包有各自的刃长与透视）、快速转向与换装、强化纹绘制、实际镇内渲染和键盘手感。未运行 Unity / Player，未改候选、共享记录或玩家档，未提交。工程 `D:/dnf`，`master@0ae590c`。token 用量或压缩阈值不可读取，无法精确判断 90%。
