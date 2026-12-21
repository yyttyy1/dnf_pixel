from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
OUT = ROOT / '.agents/art/swordsman/2026-12-22/scratch-v5-shoulder-anchor'

im = Image.open(SOURCE).convert('RGBA')
d = ImageDraw.Draw(im)
# Clear only the original free arm outside the actual shoulder seam.
d.polygon([(77, 69), (83, 69), (86, 77), (88, 89), (81, 92), (77, 82)], fill=(0, 0, 0, 0))
# Rebuild the arm continuously from the outer shoulder, with only a soft bend.
# The first segment follows the torso silhouette; the second rises behind the hair.
shoulder = (75, 64)
upper_mid = (81, 62)
elbow = (85, 56)
wrist = (85, 47)
d.line([shoulder, upper_mid, elbow], fill=(45, 35, 45, 255), width=7, joint='curve')
d.line([shoulder, upper_mid, elbow], fill=(218, 150, 121, 255), width=5, joint='curve')
d.line([shoulder, upper_mid, elbow], fill=(255, 202, 164, 255), width=3, joint='curve')
d.line([elbow, wrist], fill=(45, 35, 45, 255), width=8)
d.line([elbow, wrist], fill=(218, 150, 121, 255), width=6)
d.line([elbow, wrist], fill=(255, 202, 164, 255), width=3)
# Restore source head/hair in front to establish depth overlap.
head = Image.open(SOURCE).convert('RGBA').crop((0, 0, 128, 61))
im.alpha_composite(head, (0, 0))
d = ImageDraw.Draw(im)
# Small hand edge peeks out where the arm meets the right hair silhouette.
d.rectangle((85, 45, 87, 47), fill=(255, 202, 164, 255))
d.point((86, 48), fill=(232, 169, 138, 255))
OUT.mkdir(parents=True, exist_ok=True)
im.save(OUT / 'scratch_keypose_v5.png')
# checker-style preview with solid dark stage
bg = Image.new('RGBA', im.size, (38, 43, 55, 255)); bg.alpha_composite(im)
bg.resize((512, 512), Image.Resampling.NEAREST).convert('RGB').save(OUT / 'scratch_keypose_v5_preview.png')
print(OUT)
