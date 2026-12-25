# Tiled scaffold notes — unapproved diagnostic layout

This directory is an editable layout scaffold, not final art. It uses only original placeholder colors and simple shapes to validate coordinates, layer names, and Tiled references. No reference screenshot pixels are included.

## Locked anchors

The game-space points are copied from `docs/暮铃镇地图接入契约-v1.md` and converted to Tiled with `tiledY = 360 - gameY`: spawn (320,110), dojo (118,211), notice_board (232,174), workshop (334,211), storage (432,180), inn (520,122), gate (318,74), bridge (108,112), clock (580,196), cracked_wall (562,86).

## Inherited example, no selection

The existing A / ring-street grid is an example for the editor and export tests. Neither concept is approved. The building cells overlap some reachable points; the red region in `layout-guide.png` highlights areas to reconcile after selection. The CSV and runtime obstacles, not the example grid, define where the player can stand.

## Tiled organization

`DuskTown.tmx` is 80 × 45 cells at 8 px. Layers 00–14 are the base composition, 15–21 are state slots, and hidden object layers hold anchors, raw obstacles, 7 px expanded obstacles, HUD-safe rectangles, and foot bounds. External TSX paths are relative and point to local placeholder PNG sheets. The label `buildings.tsx` refers to `../tiles/landmarks.png` as in the production blueprint.

## Placeholder boundary

The tile sheets are deliberately flat, diagnostic colors. They do not satisfy the final pixel-art requirement for roof structure, wall texture, plants, shadows, or individual landmark silhouettes. Replace them after the user chooses a concept. Do not import these placeholder images into `Assets/Art/World/DuskTown/`.
