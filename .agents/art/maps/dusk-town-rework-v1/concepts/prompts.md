# 暮铃镇概念稿生成提示词

输入图角色固定如下：

- Image 1：画风参考。只提取像素语言、密度、比例、光照和层次，不复制其中任何具体对象或布局。
- Image 2：反面样例。只用于避开当前 M3 的稀疏草地、扁平矩形房屋和机械放射路。

## 方案 A：环街广场

```text
Use case: stylized-concept
Asset type: original top-down 3/4 pixel-art town map concept for a 640×360 game scene
Input images: Image 1: visual style and density reference only; Image 2: current M3 map to avoid repeating its sparse flat look
Primary request: design an original compact fantasy mountain-town called Dusk Town as a handcrafted pixel-art diorama. The composition must feel as dense, charming, readable and richly decorated as Image 1, while every building, prop, layout and character is original.
Scene/backdrop: a bright warm-afternoon mountain town enclosed naturally by flower beds, hedges, low stone walls, trees, a clear stream and building backs. No large empty lawn. About 55–65% of the frame is occupied by architecture, paths, flower beds, foliage and props; 35–45% remains readable walkable space.
Subject: six immediately recognizable facilities: a large dojo with broad ochre-red curved tile roof, ridge ornaments, paper banners, timber doors and stone plinth on the west; a workshop with sloped tile roof, tall chimney, soft smoke, glowing orange furnace window, tool rack and timber pile near the center-right; a small roofed timber notice board with pinned colored papers at the central plaza; a sheltered storage/equipment stall with weapon racks, copper pots, crates, rope and plank texture on the east; a two-storey inn and herb shop with warm windows, cloth awning, medicine jars, herb signboard, chimney and flower pots at upper-right; a stone-and-timber mountain gate with direction posts and paper lanterns at the top-center. Also include a blue-grey clock tower with open bell chamber, brass bell, clock face and climbing vines at the far east; a clearly broken bridge with separated abutments, posts and a visible water gap at upper-left; a winding turquoise stream on the left; a small irregular stone plaza around the notice board; at least six rounded chibi NPCs/scale markers, benches, lamps, barrels, crates, shrubs, flowers and stones.
Style/medium: authentic hand-drawn 16-bit/32-bit pixel art, crisp hard pixel clusters, restrained 1px dark structural outlines chosen by material (deep brown, deep green, blue-grey), 4–6 color ramps per material, rich micro-texture in roofs, plaster, timber, stone, leaves and water. Charming rounded chibi proportions. Every building has roof ridge, tile rows, eaves thickness, wall shading, framed doors and windows, stone foundation and contact shadow. This is an original game environment illustration, not vector art, not smooth digital painting, not 3D render.
Composition/framing: fixed orthographic top-down 3/4 game map view, 16:9 landscape, full town visible edge-to-edge. Use a clear northern landmark skyline: mountain gate, inn and clock tower rising above smaller structures; dojo anchors the west; workshop and storage anchor the center/east. Put the notice board and an open plaza slightly left of center. The stream runs vertically along the left edge and the broken bridge sits upper-left. Paths form a loop around the plaza with short branches, never six mechanical spokes. Fill every edge with organized flower beds, round tree crowns, hedges, stone posts, riverbank rocks, reeds, fences and props. Preserve clean readable floor around doors and interaction points. The closest existing anchor locations are only approximate: dojo around (118,211), notice board (232,174), workshop (334,211), storage (432,180), inn (520,122), gate (318,74), broken bridge (108,112), clock tower (580,196), cracked wall (562,86), spawn (320,110) on a 640×360 canvas.
Lighting/mood: bright warm sunny afternoon; short solid contact shadows in deep brown-green or blue-grey under buildings, trees, props and characters; luminous orange furnace and soft golden lamp accents; cheerful, inhabited, readable, not dark or rainy.
Color palette: warm cream ground; grouped pale grey-green rounded polygonal flagstones; ochre-red and coral tile roofs; beige plaster with warm highlights; dense green foliage with yellow-green highlights; turquoise water with dark teal depth and pale ripples; saturated orange, coral, yellow and pink flowers; brass/gold lamps and bells; deep brown/green/blue-grey structural lines.
Constraints: original design only; do not reproduce Image 1's layout, church, fountain, giant stump, exact flower blocks, UI frame, icons, characters or trademarked features. Do not make a sparse green field. Do not use simple rectangles or flat front-view icons as houses. Do not use radial paths from one point. No text, labels, numbers, logos, watermark, UI, HUD, resource bars or border. No modern buildings, photorealism, 3D rendering, painterly blur, anti-aliasing, soft gradients, uniform black outlines, random salt-and-pepper noise, oversized characters, or objects blocking interaction points.
```

## 5. 两版共同审查重点

- 缩略图并排时，应首先看到“密集的暖色像素箱庭”，而不是当前图的绿色底板和六个相似小屋。
- 地标必须有不同剪影；不能仅凭文字知道哪栋是工坊、旅馆或钟楼。
- 地面必须由成组圆角石板与花圃/河岸共同限定，不能是一条宽色带加噪点。
- 画面不能出现参考图中的神殿、喷泉、巨大树桩、底部图标或蓝色 UI 边框。
- 两张方案应主要改变水岸走向、广场中心和街区组织，不能只换屋顶颜色。
