---
name: pixelfx
description: 用代码制作像素风特效（pixel art VFX）与逐帧特效动画：零依赖 JS 绘制内核（颜色缓冲 + 叠加光缓冲）+ draft→render→看图→修→check 循环，可导出透明精灵表（Aseprite 风格 JSON）给 Unity 等引擎。用于给 dnf_pixel 的技能/受击/技能特效起稿、迭代、导出帧。上游 patch-gg/pixelfx（MIT）。
license: MIT
compatibility: Node 18+（本机 v22 已验）；ffmpeg 可选（GIF/MP4 预览）
---

# pixelfx（dnf_pixel 项目内版本）

上游仓库的**制作功能**已 vendor 在本技能目录：`engine/`（绘制内核 + Node 工具链 + 规范）、`references/`（创作规范与全目录）。
来源与边界见同目录 `SOURCE.txt`。**244 个现成特效与示例小人目前只作参考和灵感，不是成品素材**；本技能要用来做我们自己的特效。

## 路径约定

设 `$S = .agents/skills/pixelfx`。所有命令在 `$S/engine` 下执行（`tools/lib/fxlib.mjs` 以 `tools/..` 为 ROOT）：

```bash
cd .agents/skills/pixelfx/engine
node tools/list.mjs slash            # 按关键词搜现成特效（只看参考）
node tools/render.mjs fire/torch     # contact sheet → records/fire/torch/contact.png
node tools/check.mjs <id>            # 自动检查
```

无需安装、无需克隆（上游归档在 `.agents/tools/pixelfx-main/`，已 gitignore）。

## dnf_pixel 适配规格（优先于上游默认值）

- **项目画布**：逻辑 640×360 ×3 显示；Unity 32 PPU、正交 Size 10.5（960×540 Game 视图）。
- **主角**：128×128 透明 PNG，PPU 32（`Assets/Art/Characters/Swordsman/IdleV2/hero_idle_*.png`）。
- **不要套用上游的 24×38 示例小人（`actor: 2`）**：那是参考特效的占位，不是我们的角色。我们只取**纯特效**（`draw(p,t,o)` / `create(o)`），角色动作走 Unity Animator。
- **尺度**：上游特效按其 24×38 小人设计，直接照搬会偏小偏粗。给剑魂做特效时以主角比例为基准（建议画布 128~256 px、锚点在攻击点/脚底），必要时把粒子半径、位移、时长等参数按比例放大，并重新看图判断，不盲搬数字。
- **配色**：剑魂基础装束 = 银白短发、蓝灰/米白短装、暗红点缀；特效主色阶用冷银白→冰蓝→深蓝灰，光核留纯白；需要区分技能时可换色阶，但同一角色的主色系保持一致。可用 `PAL.*` 预设或自定 hex 数组。
- **`act` 时间轴仅取数据**：`windup / hits[{t, stop, shake, push}] / recovery` 是纯数据，可映射到 `Config/SkillEvent.csv` 的顿帧/震屏/位移；它的骨架姿势不能照搬。
- **素材留档**：自制特效源码放 `engine/src/fx/dnf/<name>.js`（kebab-case）；定稿后导出帧/精灵表存入 `.agents/art/<类别>/<日期>/` 并记录版本、参考、改动与是否接入 Unity；正式入 Unity 的帧放 `Assets/Art/FX/<name>/` 并走 `Assets/Editor/PixelArtTextureImporter.cs`（Point/无压缩/PPU32）。
- **许可**：MIT。若改写上游或 Hugo Duprez（Sprite Fusion, MIT）的具体配方，文件头保留两行 credit；不要引入 `gallery/fonts`（非 MIT）。
- **不抄原作**：只学节奏和技法，不还原 DNF 具体技能的原素材与图标。

## 工作流（draft → render → look → refine，至少 3 轮）

1. **一句话美术方向**：是什么、怎么动、什么色阶、什么节奏。例：「拔刀斩：站定蓄势 → 一帧白弧爆发 → 蓝白拖尾收束 + 迸溅火星，0.6s。」
2. **找参考**：`node tools/list.mjs <词>` 搜上游最近的 2~3 个文件，看它们的编舞和数值（`src/core/sim.js` 的 `Particles/Bits/Lights`、`p.disc` 半透明烟、`cycle`/`loopNoise` 循环）。先渲染出来看。
3. **起稿**：`node tools/new.mjs dnf/<name>`（循环加 `--loop`）生成骨架。方向开放时写 3~5 个差异明显的草稿（`<name>-a.js` …），一次渲染全部看。
4. **渲染看图**：`node tools/render.mjs dnf/<name> --zoom 3` → 用图片查看工具打开 `records/dnf/<name>/contact.png`；要动感看 `--all` / `--gif` / `--mp4`。**每轮只修最差的一处，再渲染**。
5. **检查**：`node tools/check.mjs dnf/<name>` 直到 `ok`（越界、一次性特效收尾不清空、循环接缝、无种子随机、单帧超 2ms 都会报）。删掉没留用的草稿。
6. **导出**：`node tools/render.mjs dnf/<name> --sheet` → `records/dnf/<name>/<name>.png`（透明网格）+ `.json`（Aseprite 风格帧表，`meta.pixelfx` 含 fps、loop、frameSize、pivot、columns）。
7. **定稿归档**：按上方「素材留档」写入 `.agents/art/`；用户认可后再决定是否切帧进 Unity。

## 规范要点（详见 `references/AUTHORING.md`）

- 两类特效：**纯特效** `draw(p, t, o)`（只看 t，循环天然无缝）；**模拟** `create(o)` → `{ update(dt), draw(p) }`，运行时 120Hz 步进，用 `o.seed` 的 `Rng`，禁 `Math.random()` / `Date`。
- `meta`：`name / desc / tags / size / origin / duration / loop / fps / bg / options{palette, seed}`；`(0,0)` 为锚点（脚底、命中点、枪口），x 向右 y 向下，方向性特效朝右。一次性特效在 `t = duration` 必须画空。
- 画笔：`p.px / dot / blend / disc / line / beam / circle / ellipse / ring / arc / rect / poly / tri / shade / glow / glowLight / light / sprite(字符串像素图) / text / mask / outline`。粒子：`Particles`（SPARK、MOTE、STREAK、FLAKE、VAPOUR、DUST、SMOKE、FIRE、BRAND、GRIT、EMBER、STAR）、`Bits`（SHARD/CHUNK/DRIP 碎片）、`Lights`、`Blazes`；元件 `sparkle / flare / band / crystal`；`PAL / ramp / fit / hex / mix` 色阶工具。
- 质量门槛：**线条和光，不是大色块**；每个火花/核心有光；烟用 `SMOKE/VAPOUR/DUST/p.disc` 真半透明，不许棋盘格抖动；火花随速度拉伸、会落会弹，碎片会翻滚停住；节奏分阶段（蓄势→1~2 帧白核爆发→扩散→停留→衰减）；地面环是扁椭圆；1x 下清晰有焦点；确定性、收尾干净、< 2ms/帧。
- 反模式速查：糊→减色/明确剪影；飘→`ease.outQuart/outExpo` + 白英雄帧 + 缩短；僵→每个粒子尺寸速度延迟都不同；灰→降 glow，白只留最热核心；平→光从左上；渐变/矢量感→硬色阶；循环接缝→`cycle`/`loopNoise`/整格滚动。
- 上游默认数值基准是 24×38 小人 + 2px 世界单位（Hugo 源码距离/速度需折半）；照搬到我们尺寸时记得整体放大并重看。

## 导出与 Unity 的已知注意点

- 导出的光晕以「颜色 + alpha」烘焙进精灵表：暗场景近似叠加，亮场景会偏淡。入 Unity 后若需要真叠加，给特效层单独配 Additive 材质或压暗底图测试，不要直接改 PNG。
- 精灵表是网格图 + JSON（`frames[].frame` rect、`duration` ms）；进 Unity 需一个切帧/生成 Animation Clip 的脚本（尚未编写，做第一个定稿特效时再补）。
- 需要运行时随动粒子时，再考虑把 `src/core/sim.js` 对应部分翻成 C#；当前一律离线出帧。
