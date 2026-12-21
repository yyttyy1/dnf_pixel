"""Hand-authored composite scratch draft, not AI output or separated equipment art."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
OUT = ROOT / '.agents/art/swordsman/2026-12-22/scratch-v2-free-hand'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base = Image.open(SOURCE).convert('RGBA')
    frames = [base.copy()]
    # Viewer-left hand holds the sword. Animate ONLY the viewer-right free arm.
    poses = [((77, 66), (86, 71), (88, 62)),
             ((77, 66), (90, 58), (87, 43)),
             ((77, 66), (92, 56), (86, 35)),
             ((77, 66), (91, 56), (88, 38)),
             ((77, 66), (92, 56), (86, 35)),
             ((77, 66), (86, 71), (88, 62))]
    for shoulder, elbow, hand in poses:
        frame = base.copy()
        draw = ImageDraw.Draw(frame)
        # Mask follows the exterior right arm, preserving the torso seam.
        draw.polygon([(78, 64), (84, 64), (88, 79), (89, 89),
                      (79, 91), (78, 78), (76, 70)], fill=(0, 0, 0, 0))
        draw.line([shoulder, elbow, hand], fill=(47, 38, 49, 255), width=7)
        draw.line([shoulder, elbow, hand], fill=(222, 154, 124, 255), width=5)
        draw.line([shoulder, elbow, hand], fill=(255, 205, 165, 255), width=3)
        x, y = hand
        draw.rectangle((x-2, y-2, x+2, y+2), fill=(255, 205, 165, 255))
        frames.append(frame)
    frames.append(base.copy())
    for i, frame in enumerate(frames):
        frame.save(OUT / f'scratch_{i:02}.png')
    sheet = Image.new('RGBA', (128 * len(frames), 128))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (128*i, 0))
    sheet.save(OUT / 'scratch_sheet.png')
    previews = []
    for frame in frames:
        bg = Image.new('RGBA', frame.size, (38, 43, 55, 255))
        bg.alpha_composite(frame)
        previews.append(bg.convert('RGB').resize((512, 512), Image.Resampling.NEAREST))
    previews[0].save(OUT / 'scratch_preview.gif', save_all=True,
                     append_images=previews[1:], duration=[500, 180, 180, 180, 180, 180, 220, 700], loop=0)
    print(OUT)

if __name__ == '__main__':
    main()
