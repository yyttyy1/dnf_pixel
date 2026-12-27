Deliverable character
Anchor none

FRAME 256×192, 32 PPU. C3 native foot (128,179.5), importer pivot (128,192). One art pixel per logical pixel. One side pose re-authored for each depth order. Matte dark contour, apricot skin, pomegranate hair, teal pleats; keep the light on the viewer's left.

INPUT Project-owned C3 model, J38 joints and render conventions, J48 four interchangeable keys, J55 skin map. Use project Python/Pillow ink and native PNGs for this extension. No level scene or independent engine. Output an offline model sheet and nearest-neighbour motion proof.

VIEWS Side view in both directions, right hand stays physical right. The near arm leads a vault, then falls back as the boots seek ground. Wind leap reaches overhead with a flatter key and lifted curls. Blink folds, shears across the outline, clears the character stack for exactly seven ticks and reassembles at the destination. Recoil and push-off follow the ground; airborne recoil keeps both boots tucked. Defeat holds the fallen pose.

CELLS One shared 120 Hz clock, no authored world offsets. Read the simulation's jump fraction, blink countdown and hurt timer. Save the world FX sources independently. No baked spirit, damage, trails, partners, wind, ward or ground shadow.

PARTS Tail, legs, shirt, sleeves, skirt, head, expression, palm and staff split on the same key contact as J48. Expression excluded from native skin masks. Damp small secondary movement at extremes; angle and hold are authored for each drawing, not a continuous procedural oscillator.

LOOPS One-shot, interruptible poses. Rebuild the whole selection from a single snapshot on seek, turn and retry. Compare at 1× and 4×; repeat the native simulation without a player process and verify occlusion, reset and phased ticks across all equipment.
