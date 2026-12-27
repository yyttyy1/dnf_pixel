# J58 · 试衣镜剑士四向站街

2026-12-26 16:21 上海 · 四向分件、时序、换肤蒙版与回读完成，已通知龙、J55、J56。独占 `.agents/plans/p4/next/J58/` 和 `.agents/tmp/p4-j58/`，D:/dnf `master`，未提交。

[五向试衣动画](turntable.apng) · [四向 4×](preview.png) · [原格](native.png) · [索引](index.json) · [检验记录](verification.json)

J53 原斜侧为默认姿势，J58 新画正面、右正侧、背面，镜像右正侧得左正侧。正面双眼、银灰发扣、开衫、腰扣；正侧单眼、错开双脚，握剑臂在身前；背面收束后发、后领与背褶、双裤袋、靴跟，剑柄和尾穗转去身后。配套动画每档 1680 ms，顺序为 J53 原斜侧 → 右正侧 → 背 → 左正侧 → 正，在固定脚点对照原装空手与宽袖持剑。属于分档转身，未绘制档间插帧。

- `index.js` 导出 `window.J58`，与 `index.json` 相同。按 `frame.view` 过滤 `front / right / back / left`，各 6 帧；`id` 例如 `front-i00`。四向分别从 `ms=0` 开始，延续 J53 的 0、700、880、1280、1350、1460 ms；`durationMs == holdMs`。背面保留眨眼段时间，无眼部变化。
- 画布 256×192，32 PPU，pivot (128,192)，ground (128,179.5)。层图为相对本目录路径。通常 `body → sleeves[s].back → weapons[w].image → sleeves[s].front → hands`，背面 `weaponBehind=true`，需把整剑排到 body 之前。`s=base/sleeve`，`w` 同 J53（四剑或 `none`）。头、表情、下身与非持剑臂合在 body。左向已翻，毋须再次镜像。
- 每帧 `skin.png` 是 body 和 hands 共同坐标下的并集，`skin-base.png` 对应 base-back。均为 L8、白色有效。取该层 Alpha 与蒙版交集，且仅替换 `#b65347 #e5775d #f49a79 #ffc9a5 #ffebc9` 五色，避免把正侧握手下的裤色纳入换肤。宽袖与前景腕带不换肤。

**来源与复现。** 原创造型、装备形状、动作时序取项目 J53（IdleV2 / I1），四剑逐帧原格平移或镜像至握点。头身及双袖按 PixelCore 角色部件和原格检查方法绘制，制作源 `pose.py`、`profile.py`，未导入三维校准图。这里交付的是工程 PNG 图层和数据包；未搭建 WebGL 展示页，PixelCore 网页 round 未执行。使用 Pillow，在本目录依次运行 `python -B build.py`、`python -B verify.py`、`python -B review.py`。

**实际核验。** Node VM 执行 JS 与 JSON 一致；241 张 RGBA 透明图和 48 张 L8 掩码二值检查通过。24 帧 × 2 袖 × 5 种持物共 240 组，220 组显示图不同（背面 i02–i04 保持同姿）。检验握柄在手内、384 个剑上坐标、遮挡、眨眼、脚底、镜像和时长。J55 `palette.json` 中 J58 的 144 层蒙版，逐像素与 19,357 个应换肤色点完全相同。动画读回 8400 ms，合并背面重复帧后存 28 帧。未在本包执行 Unity 集成或真人验收。

token 用量或压缩阈值不可读取，无法精确判断 90%。
