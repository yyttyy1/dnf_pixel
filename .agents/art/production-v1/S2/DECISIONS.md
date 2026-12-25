# S2 · 旧门暮照 / 2026-12-25

Deliverable: layered still, battle_tower. Anchor: ../../maps/dusk-town-rework-v1/concepts-v2/concept-a.png (colour, curved eaves, paving rosette only).

- FRAME: 1194×672 / 32 PPU / 1:1; stone and copper clusters on a 597×336 drawing grid at 2 px, 2 px being the smallest notch on a finial. Locked orthographic camera; left/top origin. Keep the bottom 158 px of active depth quiet. No resampling of game art as a texture.
- OPENING VIEW: player (280,500) faces gatekeeper (830,500); bronze bell in an open gateway above and between them. Two side arches look back down into the sunset valley. Old cracked wing walls on both sides.
- INPUT: approved town palette and gate/roof character; existing battle PNG for dimensions only; H7 scale and existing runtime HUD for negative space. Ignore the town map's world coordinates, the battle backdrop has its own bounds.
- PLANES / SHAPES / FORMS / MATERIALS / LIGHT, order from far to near:

|Plane|Shape on 597 grid|Form and material|Light and detail|
|---|---|---|---|
|Horizon|0–596 × 0–188|stepped cloud banks and receding ridges|peach sky to violet stone, light silhouette, high haze|
|Valley|two windows centred near x=111,485|orange curved roofs, layered pines|cool violet shade, amber edge, medium haze|
|Wall|full width, y=0–188, recessed deep central doorway|relief ashlar, broken 15–35 × 9–14 courses, carved archivolts and cast plinths|blue-grey, cool darks low, broad cap lights, no haze|
|Central gate|x=202–394, y=0–187|curved glazed tiled eaves and recessed passage|rich navy rafters, bronze rolled edges, anchored highlights|
|Mechanism|fixed shaft gears behind the bell|toothed cast copper, exposed rods, cut-out spokes|small warm accents, patina, contact shade|
|Bell|centred x=298, y=59–139|flared round bronze shell, cord and keeper|bright brass highlight and extended pull vs quiet oxidised bronze with raised latch|
|Terrace|y=187–310|pitched bevelled grey-buff paving, shallow fan marquetry|soft cool/warm split, broad clusters; no loose bright flecks|
|Side cheeks|x <34 and x >562, y=179–301|sheared wall ends and open fissures|exposed seam lip, no post-impact damage|
|Frame|y ≥305|carved parapet, clusters of leaves|darkest cool accents, behind HUD|

LIGHT: warm upper left key grazing stone faces (35° elevation), blue skylight reflected in recesses, no light sources or spill on the arena. Use local face geometry, bevel and occlusion to select discrete ramp steps. PALETTE: ≤256 RGB, sparse warmest accents around bell, cool stone, indigo trims and warm grey ground. MOTION: none: still. Two exclusive state layers; F3 owns any instantaneous effects.

FORMAT: editable native layers plus full-frame RGBA PNGs. Offline checks use project-screen equations and Pixelcore's image inspection, not an interactive WebGL page. No external content or paid services. QA: bell below mapped HUD, cracked abutments outside lane, read the paving in grey, test hero scale, non-integer presentation and full warning collision extents. Exclude all diagnostics from exports.
