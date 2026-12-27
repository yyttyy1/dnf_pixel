Deliverable character
Anchor none

FRAME 256×192 RGBA, 32 PPU. Ground (128,179.5), pivot (128,192), two 1 px boot edges fixed. Review at 1× and nearest 4×, never resize raw layers.

OPENING VIEW Keep the existing J48 three-quarter idle as the default. Turn in order J48 → right → back → left → front → J48. J54 supplies the four cardinal angles only.

INPUT Original C3/front, side and back models, C3-idle-v01 keys and spirit. Use J38 physical hand convention and J48's four shaft models plus empty. No combat clip, locomotion or export into the game project.

VIEWS Front: two eyes, jewel, both bows, grip on screen left. Right: one eye, clip and near hand above skirt; left: a new far-arm stance behind the hem, held out at the hip so the bow clears the heel; one visible eye and the star clip on the hidden side. Back: two ties, no face, seam, heel straps, grip on screen right, crown in front of the staff. Match the three source angles exactly at frame 0 before adding the spirit.

CELLS Four angles × 60 holds at 100 ms (6 ticks at 60 Hz). One pose per angle and time, five choices per pose. ID summoner/town/idle-{view}/{00..59}. No duplicate J48 angle.

PARTS Reuse native C3 layers split at focus. Draw body → shaft under 9×8 palm → hands and closer layers, including spirit. Preserve J48's mint, blue, garnet and gold star, thin metal glints and 4–5 px handle. Empty = 0 RGBA. Preserve C3 ramps, bright upper-left crown and dark double-curve under hair. Use integer movement only.

LOOPS Follow the same 6,000 ms C3 idle clock across views. Head and dress breathe ±1 px; hem and relaxed forearms follow 1 and 2 frames later. Blink at 1,200 and 5,000 ms. Float the rabbit and its glints to the C3 tracks. Share held layers where possible; avoid 3D spin interpolation and resampling of whole sprites.

FORMAT Rebuildable Python/Pillow, window.J54 and JSON with J48 fields plus frame.view, individual transparent PNG layers, checks and review. Verify grip occlusion and visible silhouette for every choice, unchanged feet and frame 0 matches, loop seam, empty composition, separable helper and readable back/profile details.
