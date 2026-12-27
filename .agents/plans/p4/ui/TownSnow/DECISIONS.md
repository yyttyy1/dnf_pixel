Deliverable: still — 雪松炉街，暮铃镇冬晨选稿。
Anchor: none

FRAME 1536×864, 640×360 orthographic viewport scaled ×2 with nearest sampling. 8 px timber joints, 15 px hearths, 25–65 px tall firs. One art pixel per map pixel.
OPENING VIEW (400,504)–(1040,864): gate, paired braziers, fir fringe, footprints northwest and a timber lodge. Clear 720,728 spawn and 846,602 teleport stone.
INPUT Project-owned v02 painter: authoritative placement, public buildings, quest attachments, gameplay overlay anchors. Match pixel scale, retain all seven state layers outside the base. Rebuild native layers in Pillow using pixelcore's plane/form/material/light method; Unity loads static bytes. No new game pipeline.
PLANES Rear fir band L20–83 haze 10%; snow and scattered ice L58–96, compressed paving L60–83, play plane. Shops/posts L18–94, snow cap upper rim L98; warmest local source in braziers. Nearest dark lower forest L15–78. No parallax.
SHAPES Fir fields in west 0–.08, east .94–1, upper .00–.14 and lower .85–1 fringes, islands around .29,.34 and .69,.37. Curving river .06–.14. 11 irregular wooden lodge roofs, mixed dormers and chimneys. Wide oval at .458,.518 with inset flake. Recessed fire cups in pairs at gate, verge and market. Original dojo, forge, tower, inn and south gate occlusion order retained.
FORMS Faceted tapering boughs with irregular upward ends and heavy drifts. Pitched two-face snow with overhang and relief. Cylindrical log corners and recessed windows. Water: broken horizontal ice floes. Flat carved plaza inlay with bevel. Paired boot troughs.
MATERIALS 2–6 px needles and heavy overlapping shelves, 4 px cedar courses, 1 px iron straps, brick flues in 3 px offset courses, glass lattice in 3 px panes. Edges clustered and stepped without anti-aliasing.
LIGHT Clear winter morning from upper left (azimuth 135°, elevation 40°). Blue reflected sky in pinetops and right gables. Ground contact and short southeast casts. Amber window light on timber reveals and metal fire cups on snow. New emission computed by a local falloff. Existing quest lights remain independent.
MOTION none: still. Hero, walkers, signs, rescue and clock are controlled by the existing game.
PALETTE Pine 16293f→245168→478193; snow 618cb6→afd3e5→fffdee; ember b53620→ffb338→fff6b7. Preserve the game's painted landmark colours (native truecolour).
FORMAT one fully opaque RGB PNG, no new alpha overlay, source recipe, first camera and state proof. BANNED new obstacles, borrowed sprites, static quest completion, setting sun glow. QA: gate, forge, frozen shore/bridge, inn and bell alignment; first and full progress layer composites.
