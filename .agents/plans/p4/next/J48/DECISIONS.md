Deliverable character
Anchor none

FRAME 256×192 RGBA, nearest 1× and 4×, C3 on (128,179.5), pivot (128,192). A 9×8 palm masks the 4 px shaft. Keep each key head large enough to read at the 112×84 town scale (7/16) as well.

INPUT J38 native C3 layer generators and timeline; G08 SummonGrowth item IDs and labels; J46 visuals.csv signature and key_c3 rig. C3 art owns the hand, clothing, expression, spirit, key light, outlines and original training key. No game rip or replacement body.

VIEWS One six-second diagonal idle shared by both directions, two side walks and two side runs. Keep physical hand and depth from J38 on the left. The small teeth lead, the star bow trails; new silhouettes open outward toward the boot's outside edge. Use the existing amber/green star for training. Give the forest key a pair of leaves around a split circlet, the iron key a blue crescent and long fork, the final key an angular double gold frame with a red keystone. Empty leaves the curled palm bare.

CELLS 60 + 2 × (8 walk + 8 run) native frames, 152 indices including idle alias. 100 ms per cell = 6 ticks at 60 Hz. 4 keys + 1 empty cell per pose; binary alpha, no frame cropping. Index ID by action, direction and phase.

PARTS Read-only J38 stack split at focus into rear → chosen key → palm and foreground. Keep spirit and FX as source elements; the three-pass offline player composes them with foreground. Palette from C3, warm amber key and mint fill, 2–4 px clustered metal glints, dark contour. Individual PNG layers are the raw swap assets. Retain an editable model per key. No independent weapon animation, interpolated angle or scene lighting baked into the character.

LOOPS Native 6,000 / 800 / 800 ms, gripMain at J38 grip and shaft rotates with its signed weaponTurnDeg. Equipment changes preserve phase and bearing. Check 1×/4× silhouettes and town readability; verify all poses against source hands and unarmed composition, alpha, bounds, depth order, no old-key remnants, grip contact, tip alignment, distinct final composites and deterministic playback.

FORMAT Rebuildable Python/Pillow, offline index.js + index.json and player. No writes into a model, game project or another package; only J48 artifacts and temporary p4-j48 evidence.
